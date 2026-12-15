# Wulfgaard Works | ASSEMBLER

**Structured prompt composition**  
*Chance, with craftsmanship.*

ASSEMBLER composes ordinary text, wildcard libraries and nested choices into a reproducible prompt. It requires no image model, GPU inference, language model or additional Python dependencies. Its output is a standard ComfyUI STRING, compatible with any workflow that accepts text.

## Choose your instrument

| | ASSEMBLER (Wulfgaard) | ASSEMBLER (Lite) |
| --- | --- | --- |
| Purpose | Dedicated procedural composition | Everyday prompt editor |
| Wildcard processing | Always on | Off by default; enable when needed |
| Composition settings | Visible | Revealed in Wildcard Mode |
| Diagnostics | Visible after execution | Expand **Show last composition** |
| Outputs | Prompt, breakdown, manifest | Prompt |

Both use the same engine. Lite is not a reduced-capability composition engine. In direct mode, it returns the exact authored text, without parsing, library access, random draws or manual selection validation. Hidden composition settings remain in the workflow. When enabled, Lite behaves identically to the full node; expand **Show manual selections** to edit overrides. The disclosure state and last successful execution are not saved as workflow settings. Older frontends may leave controls visible or lack the custom preview panel.

## Start composing

Add a node under **Wulfgaard Works / Composition** or open an [example workflow](../example_workflows/assembler-inline.json). Enable Wildcard Mode in Lite. Enter:

```text
A {red|blue|silver} dragon guarding a {castle|cave}.
```

Set `composition_seed` to `42`, control after generate to **fixed**, and leave `library` blank. To force blue, enter `{"1":2}` in the separate `manual_selections` field. Queue the node. The result is `A blue dragon guarding a castle.` Change the seed to 0 with the same override for `A blue dragon guarding a cave.` Clear the override to randomize both decisions.

Composition seed and image-generation seed are independent. Fix the composition seed to generate different visual interpretations of one prompt, or randomize both to explore composition and imagery. The preview reports the seed and result of the last successful execution, not the next seed in the widget. A failed execution can leave the previous successful preview visible; consult ComfyUI's error message. Connect `prompt` to your text encoder, Creative Assistant, or any other compatible STRING input.

## Use a library

Wulfgaard Works provisions two independent starter collections on first startup (see [Storage and starter libraries](ASSEMBLER-STORAGE.md)).

- **ASSEMBLER DEMO**: three small TXT files for learning, examples and reproducibility.
- **ASSEMBLER ESSENTIALS**: 36 files, 1,020 original entries, including 30 complete portrait, landscape and science-fiction templates. No external models, embeddings or LoRAs required by ASSEMBLER.

Set `library` to `ASSEMBLER ESSENTIALS` and try any of these templates with Wildcard Mode enabled:

```text
__templates/portrait__
__templates/landscape__
__templates/science-fiction__
```

Enter one reference at a time for a complete scene, or combine smaller wildcard entries within your own prompt. [Browse the starter inventory](../example_libraries/ESSENTIALS.md) for reference names and composition suggestions. The starter content is ordinary TXT; adapt your installed copy or duplicate it into a separate named collection. No other custom nodes are required to execute ASSEMBLER's examples. Image generation itself requires a separate model and workflow.

The `library` field is a text entry. Enter one exact collection folder name, not a filesystem path. Blank means inline-only composition: the node does not automatically select ESSENTIALS or search all installed collections. If you want a ready-to-use starting point, open the [Lite Essentials example](../example_workflows/assembler-lite.json), which already selects the correct library. Each collection lives under the configured ComfyUI user directory:

```text
user/__wulfgaard_works/assembler/libraries/
    MY COLLECTION/
        appearance/hair/color.txt
        wardrobe.txt
```

Each retained TXT line is one uniformly selectable entry. Use UTF-8 text, forward slashes in nested references, and omit the `.txt` extension: `__appearance/hair/color__`. Empty lines and full-line `#` comments are ignored. Duplicate entries remain separate outcomes. A line may contain a literal phrase, inline choices or references to other files in the same collection. A recognized empty or comment-only TXT file is an error. Non-TXT files are ignored, not executed. Lookup within a collection is case-insensitive; colliding names are rejected. Collection folder names follow the host filesystem's case rules.

## Supported grammar

| Example | Behavior |
| --- | --- |
| `A beautiful landscape` | Literal text |
| `{red\|blue}` | Choose one alternative |
| `__color__` | Select a line from color.txt |
| `__appearance/hair/color__` | Select from a nested file |
| `{3::red\|1::blue}` | Red has three times blue's relative weight |
| `{red\|{light\|dark} blue}` | Nested choice |
| `{wearing glasses\|}` | Optional text; an empty alternative is legal |
| `\{literal\}` | Literal braces in composition mode |
| `\__color\__` | Literal wildcard delimiters in composition mode |

The engine preserves literal whitespace and Unicode. The pipe separates alternatives only inside choices. Weight notation applies to inline alternatives, not a whole TXT line. Weights are finite nonnegative decimals; at least one weight must be positive. An explicitly selected zero-weight alternative is legal, but it is never drawn randomly. Weights are relative: `3:1` means 75% and 25%, and weights need not sum to 100. They are not model attention weights.

Escape braces, pipes, backslashes, underscores, colons and dollar signs with a backslash. Other backslashes remain literal. Unmatched braces, malformed weights and unterminated references are errors. Glob patterns, multiple-selection prefixes such as `{2$$a|b}`, named relational bindings and intentional recursive loops are not supported in this release. ComfyUI native dynamic-prompt expansion is disabled for ASSEMBLER inputs in both interfaces. Downstream nodes may still deliberately alter the composed text.

## Manual selection

The full node's breakdown and Lite's optional composition panel show structural decision addresses and one-based option numbers. Enter a JSON object in `manual_selections` to force options. The template and JSON are separate fields.

| Address | Meaning |
| --- | --- |
| `1` | First root decision |
| `2` | Second root decision |
| `1/a2/1` | First decision inside root decision 1's second inline alternative |
| `3/w2/1` | First decision inside root decision 3's second wildcard entry |

For example, use `{red|{blue|green}} {sun|rain}` and `{"1":2,"1/a2/1":2}` at seed 42 to produce `green sun`. The parent choice is pinned so the nested green option can be reached. Choosing red while keeping the green override produces `UNREACHED_OVERRIDE` instead of silently ignoring it. Repeated wildcard references have independent addresses and draws. JSON duplicate keys, malformed addresses and invalid option numbers are rejected.

Addresses are positional, not permanent identifiers. Review overrides after editing or reordering choices or library entries. The normal random ticket is consumed before a manual selection replaces it. Pinning the already selected option at the same seed preserves other selections if traversal stays the same; choosing a different branch can change subsequent draws.

## Reproducibility and outputs

For reproducible composition, preserve the exact template, seed, library bytes (including file names and line order), manual selections, engine version, resolution settings and a compatible Python RNG implementation. The core uses an isolated deterministic RNG; it never changes global random state. The library revision identifies the exact TXT snapshot, but is not mixed into the seed. Matching golden outputs have been verified across the development environment and a Windows ComfyUI installation; this is not a promise of identical RNG behavior in every future Python release. Image-generation reproducibility is a separate concern.

The full node exposes three STRING outputs: `prompt`, `breakdown` and `manifest`. The manifest schema version is 2; it records the engine version (2), seed, library name and revision, input template, output, resolution limits, manual mapping and ordered selections. Large exact integers are represented by decimal strings; manual tickets are null. The manifest does not embed the library itself, so retain its files if you need historical reproduction. The preview bounds each text field to 20,000 characters; graph outputs remain complete. Lite exposes only the prompt socket and optional human-readable diagnostics.

Named libraries are loaded again at execution time so changes cannot be masked by a stale ComfyUI cache. This can invalidate downstream caches even when the inputs appear unchanged. Inline composition uses normal graph caching. Lite's disabled mode does not request lazy composition inputs, although host graph validation still applies. Modern frontends suppress native composition-seed advancement while Lite is disabled; unsupported frontends may differ.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| `LIBRARY_NOT_FOUND` | Check the exact folder name and configured user directory. Restore a missing starter manually if desired. |
| `EMPTY_WILDCARD` or `INVALID_ENCODING` | Remove or populate the empty file; convert legacy encodings to UTF-8 deliberately. |
| `MISSING_WILDCARD` | Check the reference's path relative to the selected collection. |
| `CIRCULAR_REFERENCE` | Remove the self-reference or indirect loop from the referenced files. |
| `UNREACHED_OVERRIDE` | Pin the ancestor branch or remove the unused override. |
| `OVERRIDE_OUT_OF_RANGE` | Verify the one-based option against the current list. |
| Preview differs from current settings | Queue again; the panel is historical, not live. |
| Lite shows literal braces | Enable Wildcard Mode to interpret them. |
| Storage initialization warning | See [Storage and starter libraries](ASSEMBLER-STORAGE.md). Inline composition remains available. |

## Technical reference

### Parser API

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
This tree is an internal syntax representation, not a serialized manifest.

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
case: normalization and filesystem containment belong to the library loader.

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


### Library API and snapshot

#### Public API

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
The ComfyUI adapter supplies its own authorized collection path.

Example directory (the directory itself is not part of reference names):

```text
wildcards/
  appearance/
    hair/
      color.txt
  wardrobe.txt
```

`__appearance/hair/color__` resolves to the entries from `color.txt` during resolution; `__wardrobe__` names the other file. Paths use forward
slashes in templates even on Windows.

#### Library contract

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
  an entry are therefore not diagnosed here; resolution handles selected entries.
- An empty root is valid (e.g., for an inline-only prompt). A recognized empty
  or comment-only TXT file is an error. Any library error aborts the entire load;
  no partial snapshot is returned. `lookup()` reports unknown names explicitly.
- Resolve the explicitly selected root once. Reject descendant symlinks,
  Windows reparse points and paths that resolve outside the root. Nonregular
  TXT files are rejected. This is a local-library containment policy, not a
  hardened sandbox against hostile concurrent filesystem changes. A root alias
  explicitly supplied by the caller is resolved to its authorized target.

#### Snapshot and revision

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

#### Resource ceilings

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


### Resolution API and selection mathematics

#### Public API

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

`resolve(template, library=None, *, seed, limits=ResolutionLimits(),
manual_selections=None)` returns
an immutable `ResolutionResult`. The library argument must be a loaded
`LibrarySnapshot` or `None`; inline-only templates work without a library.
The required seed is an unsigned 64-bit Python integer (0 through 2**64 - 1).
No filesystem access, global RNG changes, model inference, or ComfyUI imports
occur during resolution. Exceptions never return a partial composition.

#### Selection mathematics (random algorithm introduced in engine version 1)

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
greater than the ticket. Zero-weight alternatives cannot be selected randomly. Manual overrides in
may explicitly select them. Equivalent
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
revision, engine version, settings, manual selections and compatible Python RNG implementation.
Golden tests freeze the current ticket sequence. Python's `getrandbits` stream
is not promised stable by this package across every future runtime; validate
golden fixtures before accepting an interpreter upgrade. Engine version is
separate from the parent Wulfgaard Works release version.

#### Trace and result

| Field | Meaning |
| --- | --- |
| `text` | Final composed prompt |
| `composition_seed` | Seed used by the local RNG |
| `library_revision` | Snapshot SHA-256, or `None` if no snapshot supplied |
| `engine_version` | Resolution algorithm version (`"2"`) |
| `limits` | Settings used for the resolution |
| `selections` | Immutable ordered tuple of `Selection` records |
| `evaluations` | Number of visited literal, choice and reference AST nodes |
| `manual_selections` | Immutable tuple of (address, one-based option) pairs |

Each selection records its kind, source location, active wildcard chain,
zero-based selected index, option count, ticket, selected integer weight and
integer total weight. A wildcard selection additionally records the canonical
file name, relative path and original physical entry line. `location.path`
is `None` for the root template; otherwise it names the source file relative
to the library. Lines and columns are one-based. Spans are half-open character
offsets into the root template or selected entry line, not absolute file byte
offsets. Each selection also has its structural `address` and `mode`. The
base random probability is recoverable as an exact rational number. Manual
selections have `ticket=None` and are forced, not randomly sampled.
The trace does not duplicate every fragment of source text and contains no
absolute library root. `dataclasses.asdict()` yields JSON-compatible data;
this is a debugging representation, not a frozen public manifest schema.
When preserving a composition for future reproduction, save the original
input template and the relevant library contents alongside the result.

#### Failure handling and bounds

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

### Integration contract

The standalone `assembler` package has no ComfyUI dependency. `nodes/assembler.py` adapts it to the host, and `nodes/assembler_lite.py` delegates enabled composition to that adapter. JavaScript presents execution results; it does not resolve choices or access files. The graph seed limit is `2**53 - 1` (exact JavaScript integer range); the standalone core accepts `2**64 - 1`. Manual JSON limits are 1,000,000 characters, 10,000 entries, 4,096 characters per address and positive integer option numbers up to 999,999,999. The adapter confines named library access to the configured collection directory and rejects descendant symlinks and reparse points. Neither node modifies libraries during execution.

## Creative Accessibility — design principle

The interface should translate creative intent into mathematical instructions. Advanced users should always retain the ability to inspect, understand and edit those instructions. Complexity available, never mandatory.

Future interfaces should let artists say: keep this character; make these outfits equally likely; rain should be twice as common as sunshine; this equipment belongs to this character; randomize everything else. Persistent named selections, relational bindings, independent named random streams, graphical probability controls and collection editing are future directions, not current features.

**Simple by design. Sophisticated by construction.** You're welcome to look under the hood. Bring a math book.

Full instruments for dedicated workflows. Lite instruments for integrated workflows. Shared engineering underneath both.

*Made by Wulfgaard Works.*
