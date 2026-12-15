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

`resolve(template, library=None, *, seed, limits=ResolutionLimits(),
manual_selections=None)` returns
an immutable `ResolutionResult`. The library argument must be a loaded
`LibrarySnapshot` or `None`; inline-only templates work without a library.
The required seed is an unsigned 64-bit Python integer (0 through 2**64 - 1).
No filesystem access, global RNG changes, model inference, or ComfyUI imports
occur during resolution. Exceptions never return a partial composition.

### Selection mathematics (random algorithm introduced in engine version 1)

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
Phase I-E1 may explicitly select them. Equivalent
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

### Trace and result

| Field | Meaning |
| --- | --- |
| `text` | Final composed prompt |
| `composition_seed` | Seed used by the local RNG |
| `library_revision` | Snapshot SHA-256, or `None` if no snapshot supplied |
| `engine_version` | Resolution algorithm version (`"2"` as of Phase I-E1) |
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

## Phase I-D — ComfyUI adapter and execution preview

This milestone registers `WulfgaardAssembler`, displayed as **ASSEMBLER
(Wulfgaard)** under **Wulfgaard Works / Composition**. It is a legacy-style
ComfyUI node, consistent with the existing instruments. The standalone core
and its engine version are unchanged; the package release remains 0.9.2
until release preparation. The startup banner now says Instruments
and counts all four registered nodes.

### Architecture: one engine, two consumers

```text
ComfyUI graph inputs (template, composition_seed, library, manual_selections)
                    |
            nodes/assembler.py
                    |
     load_library() -> resolve() -> ResolutionResult
                    |
        +-----------+-------------+
        |                         |
  result: three STRINGs      ui: preview payload
        |                         |
  CREATE / other nodes       assembler_preview.js
```

The Python node is an adapter, not a second engine. It translates host inputs
into the already tested standalone API and returns two separate channels:
`result` is a tuple in socket order; `ui` is a dictionary whose values are
lists for ComfyUI execution-message merging. JavaScript reads the payload
from `onExecuted`. It never parses wildcard syntax, chooses a ticket, reads
a library, or changes an output. The preview is not serialized in the
workflow and displays the last successful execution, not live state. A new
queue is needed after changing a template, seed, library or manual selection. If a run fails,
ComfyUI reports the Python exception; a previous successful preview may
remain visible, clearly labeled as historical. Batched execution displays
the last result. Older frontends lacking DOM widgets retain the STRING
outputs but may not display the panel.

### Node inputs and controls

| Input | Purpose |
| --- | --- |
| `template` | Multiline prompt with ASSEMBLER grammar; connect a STRING or type directly |
| `composition_seed` | Independent nonnegative integer seed, with native control-after-generate |
| `library` | Exact single collection folder name; blank means inline-only |
| `manual_selections` | Optional JSON mapping of decision addresses to one-based options; blank means random |

`dynamicPrompts: False` is deliberate: ComfyUI must not expand inline braces
before the template reaches ASSEMBLER. Fixed composition seed plus random
image seed yields multiple visual interpretations of the same prompt. The
native randomize, increment and decrement options can change composition
seeds separately. Use a literal fragment or the optional `manual_selections`
field to force a selection while keeping other decisions randomized. The
manual field was added in Phase I-E1; it does not implement named record
bindings or independent random streams.

The node's numeric seed range is 0 through 2^53 - 1, the largest exactly
representable integer in a JavaScript Number. The standalone Python API
continues to accept 0 through 2^64 - 1. Restricting the graph widget avoids
silently rounding two different seeds to the same browser value.

### Library placement and authorization

The node uses a single host-managed collection root below ComfyUI's configured
user directory (which may differ from its installation directory):

```text
user/
  __wulfgaard_works/
    assembler/
      libraries/
        DEMO/
          appearance/
            hair.txt
          wardrobe.txt
        BLACK FOX/
          ...
```

The double-underscore system directory convention is protected from public
user-directory HTTP endpoints by current ComfyUI. This is a **shared,
operator-managed collection area**, not a per-user authorization mechanism.
Anyone allowed to execute arbitrary graphs on the host may select a library
placed here. Do not place private per-user or sensitive files in this root.
Older ComfyUI versions may not provide the same HTTP directory protection.
The node does not use remote paths, accept arbitrary root paths, discover
other wildcard packs, or create folders during composition. First-start
provisioning creates the installation-local storage structure and copies the
bundled demonstration library once, separately from node execution. See
[Storage and starter libraries](ASSEMBLER-STORAGE.md) for the non-overwrite
policy and recovery instructions. Copy your own ordinary TXT wildcard
libraries into individual collection folders. Names are exact folder names as
resolved by the host filesystem; names within libraries remain case-insensitive
according to Phase I-B.

The configured user directory is the trusted anchor. Each descendant
component, including the selected collection root, is checked for symlinks,
Windows reparse points, and containment before passing it to the core loader.
Invalid names, missing collections, invalid libraries, and failed resolution
raise explicit errors. No source files are modified. Like the core loader,
these checks are for ordinary local use, not a hardened sandbox against
malicious concurrent filesystem mutation or hostile host administrators.

### Graph caching

ComfyUI's `IS_CHANGED` compares an extra cache token between executions. It
receives constants rather than resolved upstream values. A stable token for
an empty literal library allows ordinary graph caching based on template and
seed. Named, linked or unknown library inputs return `float("nan")`, the
ComfyUI convention for an always-changed input. This intentionally reloads
named libraries at execution time and avoids stale wildcard text after an
in-place edit. It also avoids fingerprinting the library twice per execution.
The tradeoff is that named-library executions can invalidate downstream
caches even if the seed and files have not changed. We will measure the
impact before adding more sophisticated cache behavior. A library revision
is always taken from the actual snapshot used to resolve the prompt.

### Outputs and interoperability

| Socket | Contract |
| --- | --- |
| `prompt` | Complete resolved text, suitable for CREATE or any STRING consumer |
| `breakdown` | Human-readable seed, revision, and ordered selection trace |
| `manifest` | JSON string with a provisional schema version 2 |

The manifest includes the input template, exact output, collection name,
library revision, engine version, limits, evaluations and ordered selection
records, including the manual selection mapping. The seed, random ticket and
integer weights are decimal strings to preserve arbitrary precision across
Python and JavaScript. A manual selection has a JSON null ticket. Selection
indices are zero-based; manual options and address segments are one-based,
matching the human breakdown. Locations and file paths have the same semantics as the core trace.
The manifest does not include the absolute library root, original file bytes,
or all available options. It is not a substitute for archiving the library.
This schema is provisional during development; consumers should inspect
`schema_version` rather than assume a permanent contract.

To avoid a very large UI payload, the panel previews at most 20,000 Python
characters of each text field plus a truncation notice. The graph outputs
remain complete. No manifest is sent to the preview. Prompt text is assigned
to read-only text area values, never interpreted as HTML. The panel has no
HTTP endpoint, browser-side RNG, or library mutation capability.

### Quick start (no image model required)

1. Restart ComfyUI and refresh the browser after installing Phase I-D.
2. Add ASSEMBLER (Wulfgaard) from Wulfgaard Works / Composition.
3. Leave `library` blank. Enter `A {3::red|1::blue} dragon guarding a {castle|cave}.`
4. Set `composition_seed` to 42 and native control-after-generate to fixed.
5. Queue the graph. The prompt and breakdown appear inside the node. It is
   an OUTPUT_NODE, so no sampler or image output is required.
6. Queue again, change the seed, then restore it. Confirm repeatability.
7. Create the DEMO collection under the path above. Put `black`, `silver`,
   and `auburn` on separate lines of `appearance/hair.txt`. Put `a black
   jacket` and `a {navy|white} suit` on separate lines of `wardrobe.txt`.
8. Set library to `DEMO` and template to
   `A woman with __appearance/hair__ hair, wearing __wardrobe__.` Queue it.
9. Replace the hair file with one line, `violet`, while ComfyUI is open.
   Queue again with the same seed. The prompt and revision must change.
10. Try a nonexistent wildcard or collection. Confirm a meaningful error
    rather than a partially resolved prompt. Restore valid inputs and queue.
11. Connect `prompt` to CREATE's Prompt Assembly Engine as an additional
    text source. Do not replace its existing assembly or Creative Assistant.
    DIRECT mode is best for testing exact prompt continuity.

### Local acceptance

```powershell
python -m unittest discover -s tests -p "test_assembler_node.py" -v
python -m unittest discover -s tests
python -m unittest test_banner
node tests/test_assembler_preview.cjs
node tests/test_readout.cjs
```

Phase I-D adds 24 Python adapter tests and 10 JavaScript preview test cases.
The 138-test combined ASSEMBLER Python suite and the preview tests passed
in an isolated Python 3.13.5 / Node.js 22.16.0 Linux environment. The adapter
tests use a folder_paths test double and real temporary library files;
registration tests use stand-ins for the existing Resolution Instruments.
Frontend tests use DOM and ComfyUI node test doubles. These are not full
ComfyUI, browser, Windows, or CREATE integration tests. In particular,
validate dynamic prompt suppression, native seed controls, library edits,
standalone queueing, graph save/reload, and subgraph execution on the local
ComfyUI installation. Windows symbolic-link tests may legitimately skip if
permissions do not allow link creation.

## Phase I-E1 — Explicit manual selection

Phase I required both manual and randomized selection. The basic interface
now supports explicit per-occurrence choices without modifying the template
or wildcard files. No new template grammar, dependency, or JavaScript
engine is introduced. The optional `manual_selections` STRING accepts JSON;
blank or `{}` retains the original random-only behavior.

### Quick start

Template:

```text
A {red|blue|silver} dragon guarding a {castle|cave}.
```

Manual selections:

```json
{"1": 2}
```

Every successful composition has a blue dragon. The second decision is
randomized using the composition seed. Enter `{"1": 2, "2": 1}` to select a
blue dragon and a castle. Blank the field to restore full randomization.
The read-only breakdown displays each decision's address, mode, selected
option, option count, base weight, and source location. Use the option
numbers in that display, not the physical TXT line numbers. No frontend
change is required: the existing preview already renders the breakdown.

### Decision addresses

Addresses are one-based decision paths. Within each sequence, count choices
and wildcard references from left to right; literal text does not count.
The selected branch is represented by `/aN`, and a selected wildcard entry
by `/wN`, followed by the next decision index in that selected sequence.

| Address | Meaning |
| --- | --- |
| `1` | First root decision |
| `2` | Second root decision |
| `1/a2/1` | First decision inside root decision 1's second inline alternative |
| `2/w3/1` | First decision inside root decision 2's third retained TXT entry |

For `{red|{blue|green}} {sun|rain}`, the mapping
`{"1":2,"1/a2/1":2}` forces green while weather remains random.
Repeated references are independently addressable. If `color.txt` has
`red`, `blue`, `{gold|silver}` as its three retained lines, the template
`__color__/__color__` with `{"1":3,"1/w3/1":2,"2":1}` yields `silver/red`.

Addresses are **positional, not durable record identifiers**. Editing
ordinary literal text does not change addresses, but adding, removing or
reordering choices or library entries can change their meaning. Clear or
review overrides after structural edits, and save the template and exact
library revision alongside the mapping. This is not automatic stale-index
protection. Persistent named IDs and relational bindings belong to Phase II.

### RNG and probability contract

At a manual decision, the engine performs the normal random draw, then
forces the requested option instead of the randomly selected one. This
preserves the downstream RNG state when pinning the option already selected
at the same seed, provided the traversal is unchanged. Choosing a different
branch can change the subsequent draw sequence. Manual selection can select a
zero-weight alternative explicitly; it remains unavailable to random draws.
The trace stores `mode: manual` and `ticket: null` because the random ticket
did not determine the chosen outcome. Its weights describe the *base random*
distribution, not the forced outcome's probability (which is one conditional
on reaching it). Random-only selection math and all original golden outputs
remain unchanged. Engine version increases to `2` for the new resolution
contract; the graph manifest becomes schema `2` because tickets may be null
and records now carry `address` and `mode`. The preview payload schema stays
at `1`; it still carries text, not manifest records.

### Strict validation

An override must target a reached decision and an existing one-based option.
If a nested override is provided, explicitly pin the ancestor selections if
you want it to remain valid when changing the seed. An unused address fails
with `UNREACHED_OVERRIDE` rather than silently being ignored. An excessive
option fails with `OVERRIDE_OUT_OF_RANGE`, including its source location.
Malformed JSON, duplicate keys, invalid addresses, boolean/fractional indices,
and non-object JSON are rejected with an `OverrideError`. The adapter accepts
at most 1,000,000 JSON characters, 10,000 overrides, 4,096 characters per
address and positive integer indices up to 999,999,999. Ordinary resolution
limits, cycle detection and library authorization still apply. No source
files are modified. The manifest includes the explicit override mapping.

Standalone API:

```python
from assembler import resolve
r = resolve("{red|blue} {sun|rain}", seed=42,
            manual_selections={"1": 2})
print(r.text)
print(r.selections[0].mode, r.selections[0].address)
```

### Acceptance gate before publication

```powershell
python -m unittest discover -s tests -p "test_assembler_overrides.py" -v
python -m unittest discover -s tests
python -m unittest test_banner
node tests/test_assembler_preview.cjs
node tests/test_readout.cjs
```

The 165 focused ASSEMBLER Python tests (27 new tests) and 10 existing
JavaScript preview tests passed in isolated Python 3.13.5 / Node 22.16.0.
The complete Resolution Instruments and branding integration suite was not
available in that environment. Package registration, frontend JS, and
package release metadata are unchanged from the corrected Phase I-D.

For live ComfyUI acceptance, restart and refresh, queue the inline example
with blank manual selections, then set `{"1":2}` and vary the seed. Test a
nested override, an invalid address, a named TXT collection after an in-place
edit, saving/reopening workflows (including an old Phase I-D workflow), and
the STRING connection to CREATE in DIRECT mode. Ensure native dynamic prompt
processing does not consume ASSEMBLER's template or override JSON. These
checks require the actual host and have not been executed here.

## Next milestone

Phase I-E2: live acceptance and any corrections, example workflows, update
the multi-instrument README and compatibility/release documentation, and
finalize package version and registry metadata. Phase II adds structured
relational libraries, persistent selections and named independent random
streams. Phase III is the larger application-style interface.

Made by Wulfgaard Works.  
*Modern technology. Old-fashioned craftsmanship.*

## ASSEMBLER (Lite) — integrated prompt authoring

Phase I-E3 adds a second interface without changing the full ASSEMBLER node
or composition engine. Lite defaults to literal prompt passthrough and reveals
composition controls only when Wildcard Mode is enabled. The full instrument
retains its three outputs and continuously visible diagnostic panel. See
[ASSEMBLER (Lite)](ASSEMBLER-LITE.md) for the interface contract, limitations,
and live acceptance gate.
