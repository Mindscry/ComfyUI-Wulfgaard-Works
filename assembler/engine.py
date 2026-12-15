"""Phase I-C: deterministic, bounded, lazy resolution of a parsed template.

Every resolve() call owns its RNG, trace, budgets, and expansion stack. The
library is an already loaded snapshot; no filesystem access occurs here.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Mapping
from dataclasses import dataclass
from random import Random
from typing import Literal as Kind

from .errors import LibraryError, ParseError, ResolutionError
from .library import LibrarySnapshot
from .parser import Choice, Literal, Sequence, Span, WildcardReference, parse_template
from .selection import _integer_weights, _ticket, _weighted_pick
from .overrides import normalize_overrides

ENGINE_VERSION = "2"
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

    Index and random ticket are zero-based. Address segments are one-based.
    The weights describe the base random distribution. A manual selection
    has no selection ticket and is forced regardless of that distribution.
    """

    kind: Kind["choice", "wildcard"]
    location: SourceLocation
    chain: tuple[str, ...]
    selected_index: int
    option_count: int
    ticket: int | None
    selected_weight: int
    total_weight: int
    wildcard_name: str | None = None
    entry_path: str | None = None
    entry_line: int | None = None
    address: str = ""
    mode: Kind["random", "manual"] = "random"


@dataclass(frozen=True)
class ResolutionResult:
    text: str
    composition_seed: int
    library_revision: str | None
    engine_version: str
    limits: ResolutionLimits
    selections: tuple[Selection, ...]
    evaluations: int
    manual_selections: tuple[tuple[str, int], ...] = ()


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
            seed: int, limits: ResolutionLimits = ResolutionLimits(),
            manual_selections: Mapping[str, int] | None = None) -> ResolutionResult:
    """Compose a template against an immutable library, with a uint64 seed.

    Root syntax is validated eagerly. Only selected wildcard entries are
    parsed and only selected alternatives are evaluated. Unknown references,
    invalid selected entries, cycles and budget violations fail explicitly.
    Manual selections use one-based option indices and structural addresses.
    All supplied addresses must be reached. A failed call returns no partial
    prompt and does not alter external state.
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
    overrides = normalize_overrides(manual_selections)
    root = _Source.root(template)
    worker = _Resolver(library, seed, limits, overrides)
    tree = worker.parse(root)
    worker.walk(tree, root, 0, "")
    if worker.remaining:
        address = min(worker.remaining)
        raise worker.error("UNREACHED_OVERRIDE",
                           f"Manual address {address!r} was not reached; check the template, library and parent selections",
                           root, Span(0, 0))
    return ResolutionResult("".join(worker.output), seed,
                            library.revision if library is not None else None,
                            ENGINE_VERSION, limits, tuple(worker.trace), worker.evaluations,
                            tuple(sorted(overrides.items())))


class _Resolver:
    def __init__(self, library: LibrarySnapshot | None, seed: int, limits: ResolutionLimits,
                 overrides: dict[str, int]):
        self.library = library
        self.rng = Random(seed)
        self.overrides = overrides
        self.remaining = set(overrides)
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

    def walk(self, tree: Sequence, source: _Source, depth: int, parent: str) -> None:
        decision = 0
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
            decision += 1
            address = f"{parent}/{decision}" if parent else str(decision)
            if isinstance(node, Choice):
                self.choice(node, source, depth, address)
            elif isinstance(node, WildcardReference):
                self.reference(node, source, depth, address)
            else:
                raise AssertionError(f"Unexpected AST node: {type(node)!r}")

    def manual_index(self, address: str, count: int, source: _Source, span: Span) -> int | None:
        if address not in self.overrides:
            return None
        option = self.overrides[address]
        if option > count:
            raise self.error("OVERRIDE_OUT_OF_RANGE",
                             f"Manual address {address!r} requests option {option}; only {count} available",
                             source, span)
        self.remaining.remove(address)
        return option - 1

    def choice(self, node: Choice, source: _Source, depth: int, address: str) -> None:
        manual = self.manual_index(address, len(node.alternatives), source, node.span)
        weights = tuple(alt.weight for alt in node.alternatives)
        # Advance the same RNG stream as an ordinary selection at this node.
        # Pinning the already-selected option therefore preserves the other
        # random choices, provided traversal remains the same.
        index, ticket, weight, total = _weighted_pick(self.rng, weights)
        mode = "random"
        if manual is not None:
            index = manual
            weight = _integer_weights(weights)[index]
            ticket = None
            mode = "manual"
        self.trace.append(Selection("choice", source.location(node.span), tuple(self.active),
                                    index, len(node.alternatives), ticket, weight, total,
                                    address=address, mode=mode))
        self.walk(node.alternatives[index].body, source, depth + 1, f"{address}/a{index + 1}")

    def reference(self, node: WildcardReference, source: _Source, depth: int, address: str) -> None:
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
        manual = self.manual_index(address, len(file.entries), source, node.span)
        ticket = _ticket(self.rng, len(file.entries))
        index = ticket if manual is None else manual
        entry = file.entries[index]
        self.trace.append(Selection("wildcard", source.location(node.span), tuple(self.active),
                                    index, len(file.entries), ticket if manual is None else None, 1, len(file.entries),
                                    file.name, file.relative_path, entry.line_number, address,
                                    "random" if manual is None else "manual"))
        self.active.append(file.name)
        self.active_keys.add(key)
        try:
            entry_source = _Source(entry.text, file.relative_path, entry.line_number)
            self.walk(self.parse(entry_source), entry_source, depth + 1, f"{address}/w{index + 1}")
        finally:
            self.active.pop()
            self.active_keys.remove(key)
