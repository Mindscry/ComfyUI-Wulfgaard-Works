"""Wulfgaard Works | ASSEMBLER — standalone prompt composition core."""

from .errors import LibraryError, ParseError
from .parser import Alternative, Choice, Literal, Node, Sequence, Span, WildcardReference, parse_template
from .library import LibraryLimits, LibrarySnapshot, WildcardEntry, WildcardFile, load_library

__all__ = [
    "Alternative", "Choice", "Literal", "Node", "ParseError", "Sequence",
    "Span", "WildcardReference", "parse_template", "LibraryError", "LibraryLimits",
    "LibrarySnapshot", "WildcardEntry", "WildcardFile", "load_library",
]
