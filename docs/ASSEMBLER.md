# Wulfgaard Works | ASSEMBLER

**Structured Prompt Composition**  
*Chance, with craftsmanship.*

Target release: Wulfgaard Works v0.10.0. Development branch: `dev/0.10.0`.
Phase I-A implements the standalone parser; Phase I-B adds read-only TXT
library ingestion. Neither resolves choices, consumes a seed, or registers a
ComfyUI node. Existing Resolution Instruments and package version metadata
are unchanged.

## Phase I-A — Grammar and parser

### Public API

```python
from assembler import parse_template, ParseError

try:
    tree = parse_template("A {young|old} woman with __hair/color__ hair.")
    print(tree)
except ParseError as exc:
    print(exc.code, exc.line, exc.column, exc.message)
```

The parser returns an immutable `Sequence` of `Literal`, `Choice`, and
`WildcardReference` objects. A `Choice` has ordered `Alternative` objects;
each contains a `Sequence` and an exact `Decimal` selection weight. All AST
objects carry a half-open `Span(start, end)` in original Python string character
offsets. Spans refer to the source, not the unescaped text. Error offsets are
zero-based; line and column are one-based, with LF as the line separator.
This tree is the contract for the next milestones, not a serialized manifest.

### Supported grammar

| Input | Interpretation |
| --- | --- |
| `A beautiful landscape` | Literal text |
| `{red\|blue}` | Two independent alternatives for a single selection |
| `__color__` | Wildcard reference |
| `__appearance/hair/color__` | Hierarchical wildcard reference |
| `{3::red\|1::blue}` | Relative selection weights |
| `{red\|{light\|dark} blue}` | Nested choice |
| `{wearing glasses\|}` | Optional inclusion |
| `\{literal\}` | Escaped braces |

Conceptual grammar (whitespace is not implicitly removed):

```text
sequence    := (literal | choice | reference)*
choice      := "{" alternative ("|" alternative)* "}"
alternative := [weight "::"] sequence
reference   := "__" relative_name "__"
```

Within a choice, unescaped `|` and `}` terminate the current alternative.
Outside choices, `|` is ordinary text. Unmatched braces and unterminated
references are errors. A single-alternative or empty group is legal.
Whitespace and Unicode are preserved in literal text. Duplicates remain
separate alternatives. A reference can contain Unicode letters or numbers,
ASCII spaces, underscores, periods, hyphens, plus signs, and slash-separated
segments. Leading/trailing whitespace, empty segments, `.` and `..`, absolute
paths, and backslash separators are rejected. Reference names retain source
case: normalization and filesystem containment belong to Phase I-B.

At the start of an alternative, a single token followed by `::` is reserved
for a weight (optional surrounding horizontal whitespace). Plain finite
signed decimals are accepted, with a 64-character token limit; negative
values and malformed weights are errors. Default weight is 1. Zero is legal
but at least one alternative in each group must have positive weight. Whitespace
after `::` is literal. Escape the first colon if a leading `::` pattern is
intended as text, e.g. `{2\::green|blue}`. Selection weights are distinct from
model prompt emphasis and future budget retention priority.

A backslash escapes `{`, `}`, `|`, `\`, `_`, `:`, and `$`. Other backslashes,
including a trailing backslash, are preserved. To write literal wildcard
markers, escape each opening and closing pair's first underscore:
`\__color\__`. The source length limit defaults to 1,000,000 characters;
choice nesting defaults to 64, with a configurable maximum of 128.

Globs (`__hair/*__`), conventional multi-select prefixes (`{2$$a|b}`), and
simple dotted binding forms (`{{operative.name}}`) are explicitly rejected
rather than silently interpreted as supported features. Additional future
syntax has not been specified or implemented.

### Local acceptance

From the repository root:

```powershell
python -m unittest discover -s tests -p "test_assembler_parser.py" -v
python -m unittest discover -s tests
```

The first command is the focused standalone test suite. The second is the
existing repository-wide regression command. Run the existing JavaScript
regression suite as well if available (`node tests/test_readout.cjs`).
The Phase I-A delivery was tested with Python 3.13.5 in isolation; the full
repository and ComfyUI runtime must still be checked locally.

## Phase I-B — TXT library ingestion

### Public API

```python
from assembler import LibraryError, LibraryLimits, load_library

try:
    library = load_library(r"D:\Creative Libraries\wildcards")
    file = library.lookup("appearance/hair/color")
    for entry in file.entries:
        print(entry.line_number, entry.text)
    print(library.revision, library.entry_count)
except LibraryError as exc:
    print(exc.code, exc.path, exc.message)
```

The caller supplies an existing directory. The engine does not assume a
ComfyUI installation, create a directory, search other roots, or change files.
The eventual ComfyUI user-data location is an integration decision for I-D.

Example directory (the directory itself is not part of reference names):

```text
wildcards/
  appearance/
    hair/
      color.txt
  wardrobe.txt
```

`__appearance/hair/color__` resolves to the entries from `color.txt` in a
future resolution pass; `__wardrobe__` names the other file. Paths use forward
slashes in templates even on Windows.

### Library contract

- Discover regular `.txt` files recursively, with case-insensitive extension
  recognition. Other file formats are ignored; they are not parsed or executed.
- Use the parser's existing reference grammar to validate filenames relative
  to the root, minus the extension. Names that cannot be addressed by that
  grammar fail the load. Lookup uses Unicode `casefold()`; original spelling
  and relative paths are retained. Case-folded collisions are errors, not
  overrides. No implicit basename fallback or glob expansion.
- Read strict UTF-8, accepting an optional initial UTF-8 BOM. Invalid encoding
  fails the load instead of silently losing text. LF, CRLF and CR are recognized
  as physical line endings. One retained line is one entry. Whitespace-only
  lines and full-line comments (first non-whitespace character `#`) are ignored.
  Retained text, including surrounding spaces and inline `#`, stays unchanged.
  Duplicates remain distinct entries. Multiline entry syntax is deferred.
- Keep inline expressions, nested references and their whitespace as raw entry
  text. No entry is parsed or randomized during ingestion. Syntax errors inside
  an entry are therefore not diagnosed here; I-C will handle selected entries.
- An empty root is valid (e.g., for an inline-only prompt). A recognized empty
  or comment-only TXT file is an error. Any library error aborts the entire load;
  no partial snapshot is returned. `lookup()` reports unknown names explicitly.
- Resolve the explicitly selected root once. Reject descendant symlinks,
  Windows reparse points and paths that resolve outside the root. Nonregular
  TXT files are rejected. This is a local-library containment policy, not a
  hardened sandbox against hostile concurrent filesystem changes. A root alias
  explicitly supplied by the caller is resolved to its authorized target.

### Snapshot and revision

`load_library()` returns a `LibrarySnapshot` with the following fields:

| Field | Meaning |
| --- | --- |
| `root` | Absolute resolved root path |
| `files` | Read-only mapping of case-folded names to `WildcardFile` |
| `revision` | SHA-256 hex digest of the recognized library contents |
| `entry_count` | Number of retained entries, including duplicates |
| `byte_count` | Total original bytes of recognized TXT files |

Each `WildcardFile` retains its original name, portable relative path, SHA-256
of the original bytes and a tuple of `WildcardEntry(text, line_number)` objects.
Line numbers are one-based and include skipped lines. Loaded snapshots and
entries are immutable; a refresh creates a new snapshot rather than mutating
an existing one. No module-level library or random state is used.

The revision is independent of the absolute root, modification times and
filesystem discovery order. It hashes a format-version prefix followed by each
recognized file (sorted by original relative POSIX path), using an eight-byte
big-endian path length, UTF-8 path bytes and the fixed-length SHA-256 digest of
its raw contents. Renames, additions, removals, comments and line-ending edits
can change the revision. Non-TXT files and empty directories do not affect it.
Copying identical files to a different root produces the same revision. This
is a fingerprint, not an archive of historical library contents.

Reload with `load_library(root)` to detect changes, including same-size edits
with unchanged timestamps. No watcher, implicit refresh, or cache has been
introduced. A load is a read of the available files, not a filesystem-wide
atomic transaction; avoid editing the library during a load.

### Resource ceilings

Defaults are deliberately configurable using `LibraryLimits`. All limits are
positive integers and apply to one load.

| Limit | Default |
| --- | ---: |
| TXT files | 10,000 |
| Bytes per file | 10 MiB |
| Total TXT bytes | 64 MiB |
| Retained entries | 500,000 |
| Discovered filesystem items (all types) | 100,000 |

Errors provide a stable `code`, human-readable `message` and relevant `path`
where available. Example: `EMPTY_WILDCARD [hair/color.txt]: No entries after
blank lines and comments are removed`. Resource ceilings are initial engineering
choices, not measured universal requirements. Files exceeding limits are not
silently truncated.

### Local acceptance

```powershell
python -m unittest discover -s tests -p "test_assembler_library.py" -v
python -m unittest discover -s tests
node tests/test_readout.cjs
```

The standalone suites cover physical line handling, duplicates, UTF-8,
case-folded collisions, exact lookup, file changes and fingerprints, immutable
snapshots, limits, links, inaccessible files, and parser interoperability.
Symlink and FIFO tests skip where the host does not permit those features.
The existing repository-wide suites and Windows-specific behavior must be
verified locally.

## Next milestone

Phase I-C: resolution against the tree using isolated random state, bounded
expansion, cycle detection, and a selection trace. No frontend or structured
relational library work is included in this milestone.

Made by Wulfgaard Works.  
*Modern technology. Old-fashioned craftsmanship.*
