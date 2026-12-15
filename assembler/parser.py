"""Phase I-A: parse wildcard templates without resolving them.

No file access, randomness, ComfyUI imports, or model dependencies.
All spans are half-open character offsets into the original template.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import re
from typing import Union

from .errors import ParseError

DEFAULT_MAX_DEPTH = 64
MAX_SUPPORTED_DEPTH = 128
DEFAULT_MAX_LENGTH = 1_000_000

_ESCAPABLE = frozenset("{}|\\_:$")
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z")
_MULTI = re.compile(r"[ \t]*(?:[0-9]+(?:-[0-9]+)?|-[0-9]+)\$\$")
_BINDING = re.compile(r"\{\{[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)+\}\}")


@dataclass(frozen=True)
class Span:
    start: int
    end: int


@dataclass(frozen=True)
class Literal:
    text: str
    span: Span


@dataclass(frozen=True)
class WildcardReference:
    name: str
    span: Span


@dataclass(frozen=True)
class Sequence:
    children: tuple[Node, ...]
    span: Span


@dataclass(frozen=True)
class Alternative:
    body: Sequence
    weight: Decimal
    span: Span


@dataclass(frozen=True)
class Choice:
    alternatives: tuple[Alternative, ...]
    span: Span


Node = Union[Literal, WildcardReference, Choice]


def parse_template(
    source: str, *, max_depth: int = DEFAULT_MAX_DEPTH,
    max_length: int = DEFAULT_MAX_LENGTH,
) -> Sequence:
    """Return an immutable syntax tree, or raise ParseError.

    Depth counts nested choice groups (the root sequence is depth zero).
    Weights are exact decimals; no random selections are performed here.
    """
    if not isinstance(source, str):
        raise TypeError("source must be a string")
    if type(max_depth) is not int or not 1 <= max_depth <= MAX_SUPPORTED_DEPTH:
        raise ValueError(f"max_depth must be an integer from 1 to {MAX_SUPPORTED_DEPTH}")
    if type(max_length) is not int or max_length < 0:
        raise ValueError("max_length must be a nonnegative integer")
    if len(source) > max_length:
        raise ParseError("TEMPLATE_TOO_LONG", f"Template exceeds {max_length} characters", source, max_length)
    return _Parser(source, max_depth).sequence(depth=0, in_choice=False)


class _Parser:
    def __init__(self, source: str, max_depth: int):
        self.source = source
        self.pos = 0
        self.max_depth = max_depth

    def fail(self, code: str, message: str, offset: int) -> None:
        raise ParseError(code, message, self.source, offset)

    def sequence(self, *, depth: int, in_choice: bool) -> Sequence:
        start = self.pos
        children: list[Node] = []
        literal: list[str] = []
        literal_start = start

        def flush() -> None:
            if literal:
                children.append(Literal("".join(literal), Span(literal_start, self.pos)))
                literal.clear()

        while self.pos < len(self.source):
            char = self.source[self.pos]
            if in_choice and char in "|}":
                break
            if char == "}":
                self.fail("UNEXPECTED_CLOSE", "Unmatched '}' (escape literal braces with a backslash)", self.pos)
            if char == "{" or self.source.startswith("__", self.pos):
                flush()
                if char == "{":
                    children.append(self.choice(depth + 1))
                else:
                    children.append(self.reference())
                continue
            if not literal:
                literal_start = self.pos
            if char == "\\" and self.pos + 1 < len(self.source) and self.source[self.pos + 1] in _ESCAPABLE:
                literal.append(self.source[self.pos + 1])
                self.pos += 2
            else:
                literal.append(char)
                self.pos += 1
        flush()
        return Sequence(tuple(children), Span(start, self.pos))

    def choice(self, depth: int) -> Choice:
        start = self.pos
        if depth > self.max_depth:
            self.fail("DEPTH_LIMIT", f"Choice nesting exceeds {self.max_depth}", start)
        if _BINDING.match(self.source, start):
            self.fail("UNSUPPORTED_BINDING", "Bound record attributes are reserved for Phase II", start)
        self.pos += 1
        if _MULTI.match(self.source, self.pos):
            self.fail("UNSUPPORTED_MULTI_SELECT", "Multiple-selection syntax is not supported in Phase I-A", self.pos)
        alternatives: list[Alternative] = []
        while True:
            alt_start = self.pos
            weight = self.weight()
            body = self.sequence(depth=depth, in_choice=True)
            alternatives.append(Alternative(body, weight, Span(alt_start, self.pos)))
            if self.pos == len(self.source):
                self.fail("UNCLOSED_CHOICE", "Choice opened here is missing '}'", start)
            delimiter = self.source[self.pos]
            self.pos += 1
            if delimiter == "}":
                break
        if not any(alt.weight > 0 for alt in alternatives):
            self.fail("ZERO_TOTAL_WEIGHT", "At least one alternative must have positive weight", start)
        return Choice(tuple(alternatives), Span(start, self.pos))

    def weight(self) -> Decimal:
        # Scan the optional prefix once, avoiding regex backtracking over
        # long runs of whitespace in ordinary unweighted prompt text.
        cursor = self.pos
        size = len(self.source)
        while cursor < size and self.source[cursor] in " \t":
            cursor += 1
        token_start = cursor
        while cursor < size and not (
            self.source[cursor].isspace() or self.source[cursor] in "{}|\\:"
        ):
            cursor += 1
        token_end = cursor
        while cursor < size and self.source[cursor] in " \t":
            cursor += 1
        if not self.source.startswith("::", cursor):
            return Decimal(1)
        token = self.source[token_start:token_end]
        if len(token) > 64 or not _DECIMAL.fullmatch(token):
            self.fail("INVALID_WEIGHT", "Expected a finite decimal weight of at most 64 characters before '::'", self.pos)
        value = Decimal(token)
        if value < 0:
            self.fail("NEGATIVE_WEIGHT", "Selection weights cannot be negative", self.pos)
        self.pos = cursor + 2
        return value

    def reference(self) -> WildcardReference:
        start = self.pos
        end = self.source.find("__", start + 2)
        if end < 0:
            self.fail("UNCLOSED_REFERENCE", "Wildcard reference opened here is missing '__'", start)
        name = self.source[start + 2:end]
        if "*" in name:
            self.fail("UNSUPPORTED_GLOB", "Glob references are reserved for a later milestone", start)
        parts = name.split("/")
        if any(not p or p in (".", "..") or p != p.strip() for p in parts):
            self.fail("INVALID_REFERENCE", "Use nonempty relative path segments without leading or trailing whitespace", start)
        if not all(ch.isalnum() or ch in " _.-+/" for ch in name):
            self.fail("INVALID_REFERENCE", "Wildcard names may contain letters, numbers, spaces, '_', '.', '-', '+', and '/'", start)
        self.pos = end + 2
        return WildcardReference(name, Span(start, self.pos))
