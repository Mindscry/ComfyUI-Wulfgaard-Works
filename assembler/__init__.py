"""Wulfgaard Works | ASSEMBLER — standalone prompt composition core."""

from .errors import LibraryError, ParseError, ResolutionError, OverrideError
from .parser import Alternative, Choice, Literal, Node, Sequence, Span, WildcardReference, parse_template
from .library import LibraryLimits, LibrarySnapshot, WildcardEntry, WildcardFile, load_library

from .overrides import parse_manual_selections

from .engine import (ENGINE_VERSION, MAX_SEED, ResolutionLimits, ResolutionResult,
                     Selection, SourceLocation, resolve)

__all__ = [
    "Alternative", "Choice", "Literal", "Node", "ParseError", "Sequence",
    "Span", "WildcardReference", "parse_template", "LibraryError", "LibraryLimits",
    "LibrarySnapshot", "WildcardEntry", "WildcardFile", "load_library",
    "ENGINE_VERSION", "MAX_SEED", "ResolutionError", "ResolutionLimits",
    "ResolutionResult", "Selection", "SourceLocation", "resolve",
    "OverrideError", "parse_manual_selections",
]
