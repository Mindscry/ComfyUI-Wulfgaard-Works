"""Phase I-B: deterministic, read-only TXT wildcard library snapshots.

The caller explicitly chooses the authorized root. No ComfyUI imports, global
library, random state, filesystem writes, or automatic cache are involved.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import io
import os
from pathlib import Path
import stat
from types import MappingProxyType
from typing import Mapping

from .errors import LibraryError, ParseError
from .parser import WildcardReference, parse_template


@dataclass(frozen=True)
class LibraryLimits:
    """Resource ceilings per load, not per reference or random selection."""

    max_files: int = 10_000
    max_file_bytes: int = 10 * 1024 * 1024
    max_total_bytes: int = 64 * 1024 * 1024
    max_entries: int = 500_000
    max_discovery_items: int = 100_000

    def __post_init__(self) -> None:
        for name in (
            "max_files", "max_file_bytes", "max_total_bytes", "max_entries",
            "max_discovery_items",
        ):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")


@dataclass(frozen=True)
class WildcardEntry:
    text: str
    line_number: int


@dataclass(frozen=True)
class WildcardFile:
    name: str
    relative_path: str
    entries: tuple[WildcardEntry, ...]
    sha256: str


@dataclass(frozen=True)
class LibrarySnapshot:
    """An immutable view of one library load; paths are relative to root.

    ``files`` is indexed by casefolded wildcard name. ``revision`` identifies
    the exact recognized filenames and file bytes, independent of root location
    and timestamps. Reload explicitly to observe changes on disk.
    """

    root: Path
    files: Mapping[str, WildcardFile]
    revision: str
    entry_count: int
    byte_count: int

    def lookup(self, name: str) -> WildcardFile:
        key = _name_key(name)
        try:
            return self.files[key]
        except KeyError:
            raise LibraryError("MISSING_WILDCARD", f"No wildcard named {name!r}", path=name) from None


def _name_key(name: str, *, path: str | None = None) -> str:
    """Use the parser's reference grammar, including delimiter constraints."""
    if not isinstance(name, str):
        raise TypeError("wildcard name must be a string")
    try:
        tree = parse_template(f"__{name}__")
        valid = (len(tree.children) == 1
                 and isinstance(tree.children[0], WildcardReference)
                 and tree.children[0].name == name)
    except ParseError:
        valid = False
    if not valid:
        raise LibraryError("INVALID_NAME", f"Invalid or unaddressable wildcard name {name!r}", path=path or name)
    return name.casefold()


def _is_link(path: Path) -> bool:
    # Path.is_junction was added in Python 3.12. On older Windows Pythons,
    # lstat's reparse attribute also identifies junctions and other reparse
    # points. Reject all descendant reparse points rather than following them.
    info = path.lstat()
    return (stat.S_ISLNK(info.st_mode)
            or bool(getattr(info, "st_file_attributes", 0)
                    & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)))


def _check_contained(path: Path, root: Path) -> None:
    relative = path.relative_to(root).as_posix()
    if _is_link(path):
        raise LibraryError("LINK_NOT_ALLOWED", "Links and reparse points are not followed inside a library", path=relative)
    if not path.resolve(strict=True).is_relative_to(root):
        raise LibraryError("OUTSIDE_ROOT", "Path resolves outside the authorized library", path=relative)


def _discover(root: Path, limits: LibraryLimits) -> list[Path]:
    """Discover regular TXT files in a stable order; do not traverse links."""
    directories = [root]
    files: list[Path] = []
    seen = 0
    while directories:
        directory = directories.pop()
        relative = directory.relative_to(root).as_posix()
        try:
            if directory != root:
                _check_contained(directory, root)
            children: list[Path] = []
            with os.scandir(directory) as scan:
                for entry in scan:
                    seen += 1
                    if seen > limits.max_discovery_items:
                        raise LibraryError("DISCOVERY_LIMIT", f"More than {limits.max_discovery_items} filesystem items", path=relative)
                    children.append(Path(entry.path))
            subdirectories: list[Path] = []
            for child in sorted(children, key=lambda p: p.name):
                relative = child.relative_to(root).as_posix()
                _check_contained(child, root)
                mode = child.lstat().st_mode
                if stat.S_ISDIR(mode):
                    subdirectories.append(child)
                elif child.suffix.casefold() == ".txt":
                    if not stat.S_ISREG(mode):
                        raise LibraryError("NOT_REGULAR_FILE", "Wildcard source must be a regular file", path=relative)
                    files.append(child)
                    if len(files) > limits.max_files:
                        raise LibraryError("FILE_COUNT_LIMIT", f"More than {limits.max_files} TXT files", path=relative)
            directories.extend(reversed(subdirectories))
        except (OSError, RuntimeError) as exc:
            raise LibraryError("DISCOVERY_FAILED", str(exc), path=relative) from exc
    return sorted(files, key=lambda p: p.relative_to(root).as_posix())


def load_library(root: str | os.PathLike[str], *, limits: LibraryLimits = LibraryLimits()) -> LibrarySnapshot:
    """Load an explicit directory as an immutable, deterministic snapshot.

    One nonblank, noncomment physical line is one entry. UTF-8 with an optional
    BOM is required; whitespace on retained lines and duplicate entries survive.
    Nested wildcard expressions are kept verbatim for the resolution engine.
    A bad file fails the entire load. An empty directory is valid for inline-only
    templates. Files are never changed, and no implicit search roots are used.
    """
    try:
        authorized = Path(root).resolve(strict=True)
        if not authorized.is_dir():
            raise LibraryError("INVALID_ROOT", "Library root must be a directory", path=str(root))
    except (OSError, RuntimeError, ValueError) as exc:
        if isinstance(exc, LibraryError):
            raise
        raise LibraryError("INVALID_ROOT", str(exc), path=str(root)) from exc
    if not isinstance(limits, LibraryLimits):
        raise TypeError("limits must be a LibraryLimits instance")

    files: dict[str, WildcardFile] = {}
    total_bytes = 0
    entry_count = 0
    revision = hashlib.sha256(b"wulfgaard-assembler-txt-library-v1\x00")
    for path in _discover(authorized, limits):
        relative = path.relative_to(authorized).as_posix()
        name = relative[:-4]  # exactly the recognized .txt extension
        key = _name_key(name, path=relative)
        if key in files:
            raise LibraryError("DUPLICATE_NAME", f"Conflicts with {files[key].relative_path!r} under case-insensitive lookup", path=relative)
        try:
            _check_contained(path, authorized)
            if not stat.S_ISREG(path.lstat().st_mode):
                raise LibraryError("NOT_REGULAR_FILE", "Wildcard source must be a regular file", path=relative)
            remaining = limits.max_total_bytes - total_bytes
            with path.open("rb") as stream:
                raw = stream.read(min(limits.max_file_bytes, remaining) + 1)
        except (OSError, RuntimeError) as exc:
            raise LibraryError("READ_FAILED", str(exc), path=relative) from exc
        if len(raw) > limits.max_file_bytes:
            raise LibraryError("FILE_SIZE_LIMIT", f"File exceeds {limits.max_file_bytes} bytes", path=relative)
        if len(raw) > remaining:
            raise LibraryError("TOTAL_SIZE_LIMIT", f"Library exceeds {limits.max_total_bytes} bytes", path=relative)
        total_bytes += len(raw)
        try:
            content = raw.decode("utf-8-sig", errors="strict")
        except UnicodeDecodeError as exc:
            raise LibraryError("INVALID_ENCODING", f"Expected UTF-8; invalid byte at offset {exc.start}", path=relative) from exc

        entries: list[WildcardEntry] = []
        # Universal newline conversion handles LF, CRLF and CR without
        # treating other Unicode whitespace as a physical line separator.
        with io.StringIO(content, newline=None) as lines:
            for number, line in enumerate(lines, 1):
                line = line.removesuffix("\n")
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                entry_count += 1
                if entry_count > limits.max_entries:
                    raise LibraryError("ENTRY_LIMIT", f"Library exceeds {limits.max_entries} entries", path=relative)
                entries.append(WildcardEntry(line, number))
        if not entries:
            raise LibraryError("EMPTY_WILDCARD", "No entries after blank lines and comments are removed", path=relative)
        digest = hashlib.sha256(raw).digest()
        files[key] = WildcardFile(name, relative, tuple(entries), digest.hex())
        # Length framing prevents ambiguous concatenations. The fixed-length
        # content digest commits to exact source bytes, not only parsed lines.
        encoded_path = relative.encode("utf-8")
        revision.update(len(encoded_path).to_bytes(8, "big"))
        revision.update(encoded_path)
        revision.update(digest)

    return LibrarySnapshot(authorized, MappingProxyType(dict(sorted(files.items()))),
                           revision.hexdigest(), entry_count, total_bytes)
