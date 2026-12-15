"""Phase I-C: deterministic, bounded, lazy resolution of a parsed template.

Every resolve() call owns its RNG, trace, budgets, and expansion stack. The
library is an already loaded snapshot; no filesystem access occurs here.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from random import Random
from typing import Literal as Kind

from .errors import LibraryError, ParseError, ResolutionError
from .library import LibrarySnapshot
from .parser import Choice, Literal, Sequence, Span, WildcardReference, parse_template
from .selection import _ticket, _weighted_pick

ENGINE_VERSION = "1"
MAX_SEED = (1 << 64) - 1


@dataclass(frozen=True)
class ResolutionLimits:
    """Resource ceilings for a single resolution (including the root source)."""

    max_depth: int = 64
    max_evaluations: int = 10_000
    max_output_chars: int = 1_000_000
    max_template_chars: int = 1_000_000
    max_source_chars: int = 8_000_000

    def __post_init__(self) -> None:
        for name in ("max_depth", "max_evaluations", "max_output_chars",
                     "max_template_chars", "max_source_chars"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if self.max_depth > 128:
            raise ValueError("max_depth must not exceed 128")


@dataclass(frozen=True)
class SourceLocation:
    """Location in the root template or a physical line of a library file.

    Span offsets are relative to the parsed source string, i.e. the entire
    root template or the selected physical line, not to a file's raw bytes.
    """

    path: str | None
    line: int
    column: int
    span: Span


@dataclass(frozen=True)
class Selection:
    """One choice or wildcard decision in depth-first execution order.

    Index and ticket are zero-based. The probability of the selected option
    is exactly selected_weight / total_weight, conditional on reaching it.
    """

    kind: Kind["choice", "wildcard"]
    location: SourceLocation
    chain: tuple[str, ...]
    selected_index: int
    option_count: int
    ticket: int
    selected_weight: int
    total_weight: int
    wildcard_name: str | None = None
    entry_path: str | None = None
    entry_line: int | None = None


@dataclass(frozen=True)
class ResolutionResult:
    text: str
    composition_seed: int
    library_revision: str | None
    engine_version: str
    limits: ResolutionLimits
    selections: tuple[Selection, ...]
    evaluations: int


@dataclass(frozen=True)
class _Source:
    text: str
    path: str | None = None
    first_line: int = 1
    newline_offsets: tuple[int, ...] = ()

    @classmethod
    def root(cls, text: str) -> _Source:
        return cls(text, newline_offsets=tuple(i for i, char in enumerate(text) if char == "\n"))

    def location(self, span: Span) -> SourceLocation:
        # Binary search avoids rescanning the template for every trace event.
        preceding = bisect_right(self.newline_offsets, span.start - 1)
        last = self.newline_offsets[preceding - 1] if preceding else -1
        return SourceLocation(self.path, self.first_line + preceding,
                              span.start - last, span)


def resolve(template: str, library: LibrarySnapshot | None = None, *,
            seed: int, limits: ResolutionLimits = ResolutionLimits()) -> ResolutionResult:
    """Compose a template against an immutable library, with a uint64 seed.

    Root syntax is validated eagerly. Only selected wildcard entries are
    parsed and only selected alternatives are evaluated. Unknown references,
    invalid selected entries, cycles and budget violations fail explicitly.
    A failed call returns no partial prompt and does not alter external state.
    """
    if not isinstance(template, str):
        raise TypeError("template must be a string")
    if library is not None and not isinstance(library, LibrarySnapshot):
        raise TypeError("library must be a LibrarySnapshot or None")
    if type(seed) is not int or not 0 <= seed <= MAX_SEED:
        raise ValueError(f"seed must be an integer from 0 to {MAX_SEED}")
    if not isinstance(limits, ResolutionLimits):
        raise TypeError("limits must be a ResolutionLimits instance")
    # Validate size before indexing lines or allocating any parser structures.
    if len(template) > min(limits.max_template_chars, limits.max_source_chars):
        code = ("TEMPLATE_TOO_LONG" if len(template) > limits.max_template_chars
                else "SOURCE_LIMIT")
        raise ResolutionError(code, "Root template exceeds the configured source budget",
                              path=None, line=1, column=1, offset=0)
    root = _Source.root(template)
    worker = _Resolver(library, seed, limits)
    tree = worker.parse(root)
    worker.walk(tree, root, 0)
    return ResolutionResult("".join(worker.output), seed,
                            library.revision if library is not None else None,
                            ENGINE_VERSION, limits, tuple(worker.trace), worker.evaluations)


class _Resolver:
    def __init__(self, library: LibrarySnapshot | None, seed: int, limits: ResolutionLimits):
        self.library = library
        self.rng = Random(seed)
        self.limits = limits
        self.output: list[str] = []
        self.output_chars = 0
        self.source_chars = 0
        self.evaluations = 0
        self.trace: list[Selection] = []
        self.active: list[str] = []
        self.active_keys: set[str] = set()

    def error(self, code: str, message: str, source: _Source, span: Span,
              *, chain: tuple[str, ...] | None = None) -> ResolutionError:
        location = source.location(span)
        return ResolutionError(code, message, path=location.path, line=location.line,
                               column=location.column, offset=span.start,
                               chain=tuple(self.active) if chain is None else chain)

    def parse(self, source: _Source) -> Sequence:
        # Count each expansion even if the same entry is selected again.
        self.source_chars += len(source.text)
        if self.source_chars > self.limits.max_source_chars:
            raise self.error("SOURCE_LIMIT", "Total expanded source exceeds configured limit",
                             source, Span(0, 0))
        try:
            return parse_template(source.text, max_depth=self.limits.max_depth,
                                  max_length=self.limits.max_template_chars)
        except ParseError as exc:
            raise self.error(exc.code, exc.message, source,
                             Span(exc.offset, exc.offset)) from exc

    def walk(self, tree: Sequence, source: _Source, depth: int) -> None:
        for node in tree.children:
            self.evaluations += 1
            if self.evaluations > self.limits.max_evaluations:
                raise self.error("EVALUATION_LIMIT", "Too many evaluated AST nodes", source, node.span)
            if isinstance(node, Literal):
                self.output_chars += len(node.text)
                if self.output_chars > self.limits.max_output_chars:
                    raise self.error("OUTPUT_LIMIT", "Resolved text exceeds configured character limit",
                                     source, node.span)
                self.output.append(node.text)
                continue
            if depth >= self.limits.max_depth:
                raise self.error("DEPTH_LIMIT", "Combined choice and wildcard depth exceeds configured limit",
                                 source, node.span)
            if isinstance(node, Choice):
                self.choice(node, source, depth)
            elif isinstance(node, WildcardReference):
                self.reference(node, source, depth)
            else:
                raise AssertionError(f"Unexpected AST node: {type(node)!r}")

    def choice(self, node: Choice, source: _Source, depth: int) -> None:
        index, ticket, weight, total = _weighted_pick(
            self.rng, tuple(alt.weight for alt in node.alternatives))
        self.trace.append(Selection("choice", source.location(node.span), tuple(self.active),
                                    index, len(node.alternatives), ticket, weight, total))
        self.walk(node.alternatives[index].body, source, depth + 1)

    def reference(self, node: WildcardReference, source: _Source, depth: int) -> None:
        if self.library is None:
            raise self.error("MISSING_WILDCARD", f"No library supplied for {node.name!r}", source, node.span)
        try:
            file = self.library.lookup(node.name)
        except LibraryError as exc:
            raise self.error(exc.code, exc.message, source, node.span) from exc
        key = file.name.casefold()
        if key in self.active_keys:
            chain = (*self.active, file.name)
            raise self.error("CIRCULAR_REFERENCE", "Wildcard already active in this expansion",
                             source, node.span, chain=chain)
        index = _ticket(self.rng, len(file.entries))
        entry = file.entries[index]
        self.trace.append(Selection("wildcard", source.location(node.span), tuple(self.active),
                                    index, len(file.entries), index, 1, len(file.entries),
                                    file.name, file.relative_path, entry.line_number))
        self.active.append(file.name)
        self.active_keys.add(key)
        try:
            entry_source = _Source(entry.text, file.relative_path, entry.line_number)
            self.walk(self.parse(entry_source), entry_source, depth + 1)
        finally:
            self.active.pop()
            self.active_keys.remove(key)
