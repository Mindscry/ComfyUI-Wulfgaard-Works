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

## Phase I-C — Deterministic resolution

### Public API

```python
from assembler import load_library, resolve, ResolutionError
from dataclasses import asdict
import json

library = load_library(r"D:\Creative Libraries\wildcards")
result = resolve("A {3::young|1::elderly} woman with __hair/color__ hair.",
                 library, seed=42)
print(result.text)
print(json.dumps(asdict(result), indent=2, ensure_ascii=False))
```

`resolve(template, library=None, *, seed, limits=ResolutionLimits())` returns
an immutable `ResolutionResult`. The library argument must be a loaded
`LibrarySnapshot` or `None`; inline-only templates work without a library.
The required seed is an unsigned 64-bit Python integer (0 through 2**64 - 1).
No filesystem access, global RNG changes, model inference, or ComfyUI imports
occur during resolution. Exceptions never return a partial composition.

### Selection mathematics (engine version 1)

For alternatives with nonnegative weights `w_i`, conditional on reaching that
choice, the probability of choosing alternative `i` is `w_i / sum(w)`.
The parser supplies exact `Decimal` weights. The selection module converts them
to integer ratios using `Decimal.as_integer_ratio()`, a least common denominator
and a common greatest divisor. This avoids floating-point rounding and ambient
Decimal precision effects. For example:

```text
{0.25::red|1.50::blue|0::green|0.50::silver}
weights:    0.25   1.50   0   0.50
integers:      1      6   0      2
intervals:  [0,1) [1,7) empty [7,9)
probability: 1/9    6/9   0    2/9
```

Sample an integer ticket uniformly from `[0, sum(integer_weights))`. Draw
`(total - 1).bit_length()` random bits from a local `random.Random(seed)`;
reject candidates outside the interval and draw again. Modulo reduction is
not used, because it could bias the outcome. A total of one produces ticket
zero without consuming random bits. Select the first cumulative weight strictly
greater than the ticket. Zero-weight alternatives cannot be selected. Equivalent
relative weights, such as `3:1` and `0.3:0.1`, use identical ticket ranges.
Wildcard entries are sampled uniformly by their original retained line index;
duplicates remain separate outcomes. No `weight::` convention is applied to an
entire TXT line; use weighted inline choices or repeated entries instead.

The RNG is local to the call, seeded once. Walk the AST from left to right,
depth first. Record a selection before expanding its chosen branch or entry.
Only the chosen branch is evaluated; deterministic single-outcome decisions
are traced but consume no random bits. Root syntax is validated in full,
including unselected branches. Only selected library entries are parsed;
unused invalid entries or missing references in unselected branches are not
reported until reached. All selected entry text is itself parsed, so nested
choices and nested wildcard references work. Literal whitespace is preserved.

Repeated wildcard references are separate draws, not persistent bindings.
Sibling choices are not separately seeded. Editing earlier stochastic choices
may shift later draws; named independent streams and relational binding are
reserved for later phases. Library revisions are recorded, not mixed into the
RNG seed: unrelated library edits change the fingerprint but do not alter the
selection stream. Reproducibility requires the same template, seed, library
revision, engine version, settings and compatible Python RNG implementation.
Golden tests freeze the current ticket sequence. Python's `getrandbits` stream
is not promised stable by this package across every future runtime; validate
golden fixtures before accepting an interpreter upgrade. Engine version is
separate from the parent Wulfgaard Works release version.

### Trace and result

| Field | Meaning |
| --- | --- |
| `text` | Final composed prompt |
| `composition_seed` | Seed used by the local RNG |
| `library_revision` | Snapshot SHA-256, or `None` if no snapshot supplied |
| `engine_version` | Resolution algorithm version (`"1"`) |
| `limits` | Settings used for the resolution |
| `selections` | Immutable ordered tuple of `Selection` records |
| `evaluations` | Number of visited literal, choice and reference AST nodes |

Each selection records its kind, source location, active wildcard chain,
zero-based selected index, option count, ticket, selected integer weight and
integer total weight. A wildcard selection additionally records the canonical
file name, relative path and original physical entry line. `location.path`
is `None` for the root template; otherwise it names the source file relative
to the library. Lines and columns are one-based. Spans are half-open character
offsets into the root template or selected entry line, not absolute file byte
offsets. The selected probability is recoverable as an exact rational number.
The trace does not duplicate every fragment of source text and contains no
absolute library root. `dataclasses.asdict()` yields JSON-compatible data;
this is a debugging representation, not a frozen public manifest schema.
When preserving a composition for future reproduction, save the original
input template and the relevant library contents alongside the result.

### Failure handling and bounds

The resolver keeps a case-folded set of currently active wildcard files and
an ordered stack of their original names. A reference back to any active file
is an immediate `CIRCULAR_REFERENCE`, including self-references or indirect
cycles. The stack unwinds after each entry, allowing independent sibling
references to reuse the same wildcard. A potentially terminating recursive
library is still rejected when a cycle is actually reached; recursive loops
are not an intentional language feature.

`ResolutionError` provides `code`, `message`, `path`, `line`, `column`, `offset`
and `chain`. Selected-entry parse failures retain the original parser error
code and translate its location to the physical TXT line. Missing references
and resource limits are explicit errors rather than silent substitutions.
For example, a cycle could report:

```text
CIRCULAR_REFERENCE [b.txt:1:1]: Wildcard already active in this expansion (expansion: a -> b -> a)
```

Defaults, configurable via `ResolutionLimits`:

| Limit | Default |
| --- | ---: |
| Combined nested choice/wildcard depth | 64 (maximum configurable 128) |
| Evaluated AST nodes | 10,000 |
| Output characters | 1,000,000 |
| Characters per root template or selected entry | 1,000,000 |
| Cumulative source characters parsed, including repeated entries | 8,000,000 |

Root length violations point to the beginning of the template; selected-entry
syntax and expansion errors identify the relevant source. The source budget
counts parsed characters, even if no output is produced, and complements the
node and output limits. These are local resource bounds, not a process-level
memory or time sandbox. There is no automatic parsed-entry cache yet.

### Local acceptance

```powershell
python -m unittest discover -s tests -p "test_assembler_engine.py" -v
python -m unittest discover -s tests
node tests/test_readout.cjs
```

The new 48 tests cover exact rational weights, rejection sampling, interval
boundaries, zero weights, golden seeds, RNG isolation, hash-seed independence,
selected-branch evaluation, file locations, cycles, resource ceilings, trace
serialization and snapshot isolation. The combined standalone suite has 114
tests. No model or GPU is needed. Python 3.13.5 isolated testing is not a
substitute for the full repository and local ComfyUI acceptance tests.

## Next milestone

Phase I-D: connect the resolver to ComfyUI with an independent composition
seed, safe user-library selection, cache invalidation and a readable result
preview. Manual selection/override behavior still needs an integration design;
there is no frontend, node registration, or relational library implementation
in I-C. Phase I-E will finalize integration regression and release packaging.

Made by Wulfgaard Works.  
*Modern technology. Old-fashioned craftsmanship.*
