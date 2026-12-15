"""Validate explicit manual selections, independently of ComfyUI.

Addresses are positional within a particular template and library revision;
these are not persistent record IDs. All user-facing indices are one-based.
"""
from __future__ import annotations

from collections.abc import Mapping
import json
import re

from .errors import OverrideError

MAX_OVERRIDE_CHARS = 1_000_000
MAX_OVERRIDES = 10_000
MAX_OVERRIDE_ADDRESS = 4096
MAX_OVERRIDE_INDEX = 999_999_999
_ADDRESS = re.compile(r"[1-9][0-9]{0,8}(?:/[aw][1-9][0-9]{0,8}/[1-9][0-9]{0,8})*\Z")


def normalize_overrides(overrides: Mapping[str, int] | None) -> dict[str, int]:
    """Take a validated private copy; never mutate the caller's mapping."""
    if overrides is None:
        return {}
    if not isinstance(overrides, Mapping):
        raise OverrideError("INVALID_OVERRIDES", "Manual selections must be an address-to-option mapping")
    if len(overrides) > MAX_OVERRIDES:
        raise OverrideError("OVERRIDE_LIMIT", f"At most {MAX_OVERRIDES} manual selections are supported")
    result = {}
    for address, index in overrides.items():
        if (not isinstance(address, str) or len(address) > MAX_OVERRIDE_ADDRESS
                or not _ADDRESS.fullmatch(address)):
            raise OverrideError("INVALID_OVERRIDE_ADDRESS", "Use a one-based decision address such as '1' or '2/a1/1'")
        if type(index) is not int or not 1 <= index <= MAX_OVERRIDE_INDEX:
            raise OverrideError("INVALID_OVERRIDE_INDEX", f"Option for {address!r} must be a positive integer (one-based)")
        result[address] = index
    return result


def parse_manual_selections(text: str) -> dict[str, int]:
    """Parse a bounded JSON object from a UI or other text input.

    Blank text is equivalent to an empty object. Duplicate keys are errors,
    rather than silently allowing the last value to win.
    """
    if not isinstance(text, str):
        raise OverrideError("INVALID_OVERRIDES", "Manual selections must be JSON text")
    if len(text) > MAX_OVERRIDE_CHARS:
        raise OverrideError("OVERRIDE_LIMIT", f"Manual selection text exceeds {MAX_OVERRIDE_CHARS} characters")
    if not text.strip():
        return {}

    def unique_object(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise OverrideError("DUPLICATE_OVERRIDE", "Duplicate key in manual selections")
            obj[key] = value
        return obj

    try:
        parsed = json.loads(text, object_pairs_hook=unique_object)
    except OverrideError:
        raise
    except (ValueError, RecursionError) as exc:
        raise OverrideError("INVALID_OVERRIDE_JSON", "Manual selections must be a valid JSON object, e.g. {\"1\": 2}") from exc
    # JSON null is not an empty object (Python's None is allowed only in the API).
    if not isinstance(parsed, dict):
        raise OverrideError("INVALID_OVERRIDES", "Manual selections must be a JSON object")
    return normalize_overrides(parsed)
