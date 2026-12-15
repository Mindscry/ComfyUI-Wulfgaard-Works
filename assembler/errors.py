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


class ResolutionError(ValueError):
    """Resolution failed at a template or library location; no partial result."""

    def __init__(self, code: str, message: str, *, path: str | None,
                 line: int, column: int, offset: int, chain: tuple[str, ...] = ()):
        self.code = code
        self.message = message
        self.path = path
        self.line = line
        self.column = column
        self.offset = offset
        self.chain = chain
        location = path if path is not None else "<template>"
        trail = f" (expansion: {' -> '.join(chain)})" if chain else ""
        super().__init__(f"{code} [{location}:{line}:{column}]: {message}{trail}")


class OverrideError(ValueError):
    """Invalid manual selection input before template resolution."""

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")
