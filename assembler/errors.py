"""Source-aware diagnostics for ASSEMBLER's standalone core."""


class ParseError(ValueError):
    """An invalid template, with a stable code and precise source location."""

    def __init__(self, code: str, message: str, source: str, offset: int):
        self.code = code
        self.message = message
        self.offset = offset
        self.line = source.count("\n", 0, offset) + 1
        self.column = offset - source.rfind("\n", 0, offset)
        super().__init__(f"{code} at {self.line}:{self.column}: {message}")


class LibraryError(ValueError):
    """Library discovery, loading, or lookup failed; no partial snapshot is returned."""

    def __init__(self, code: str, message: str, *, path: str | None = None):
        self.code = code
        self.message = message
        self.path = path
        location = f" [{path}]" if path is not None else ""
        super().__init__(f"{code}{location}: {message}")
