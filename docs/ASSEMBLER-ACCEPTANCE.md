# ASSEMBLER | Phase I-E2 — Live acceptance

*Chance, with craftsmanship.*

This is the pre-release acceptance kit for `dev/0.10.0` (package version
`0.9.2` until release preparation). It adds two example workflows, an
operator-installed demonstration collection, and six example regression tests.
It does not alter the engine, adapter, frontend, registration or release version.

## 1. Automated gate

From the repository root:

```powershell
python -m unittest discover -s tests -p "test_assembler_examples.py" -v
python -m unittest discover -s tests
python -m unittest test_banner
node tests/test_assembler_preview.cjs
node tests/test_readout.cjs
```

The example tests execute the real Python adapter using a temporary ComfyUI
user-directory stand-in. They do not execute a real ComfyUI graph or browser.
The examples use workflow JSON version 0.4, with the seed control serialized
as `fixed` in the widget array. Actual frontend import and persistence need
verification. If importing shifts the controls, create the node manually
using the values below and report the import discrepancy.

## 2. Install the sample collection

Copy the entire `example_libraries/ASSEMBLER DEMO` directory into the following
location under your configured ComfyUI user directory (normally `ComfyUI/user`):

```text
__wulfgaard_works/assembler/libraries/ASSEMBLER DEMO/
    appearance/hair/color.txt
    wardrobe/formal.txt
    environment/weather.txt
```

Create the parent directories if needed. Do not replace an existing collection
of the same name without backing it up. Do not copy into `user/default` or into
`custom_nodes`. The example library is an ordinary portable TXT collection.
The repository copy is the canonical example; edit only the installed copy
for the cache test. No application code installs or writes library files.

## 3. Live checks

Restart ComfyUI and refresh the browser. Load `example_workflows/assembler-inline.json`
using the workflow loader. Queue without a model. Seed control must be **fixed**
for all exact-output checks. Check the actual seed shown in the last successful
execution preview, not just the next seed in the widget.

| ID | Check | Expected | Local status |
| --- | --- | --- | --- |
| LIVE-01 | Start ComfyUI; locate ASSEMBLER (Wulfgaard) under Wulfgaard Works / Composition | Four registered instruments; no import error; existing Resolution nodes present | Pass |
| LIVE-02 | Open inline example and queue | `A blue dragon guarding a castle.` (seed 42) | Pass |
| LIVE-03 | Set seed 0, keep manual mapping | `A blue dragon guarding a cave.` | Pass |
| LIVE-04 | Restore seed 42, queue twice | Same text and breakdown; cache reuse is acceptable | Pass |
| LIVE-05 | Use nested override case below | `green sun`; two manual decisions, one random | Pass |
| LIVE-06 | Use escaped template case below | `Literal {red\|blue}; __color__. red` (literal braces preserved) | Pass |
| LIVE-07 | Open library example, queue | `A young woman with silver hair, wearing a white suit, under snow.` | Pass |
| LIVE-08 | Edit installed color file and requeue without changing widgets | Copper replaces silver; revision changes; other words unchanged | Pass |
| LIVE-09 | Restore the original color file and requeue | Original text and revision return | Pass |
| LIVE-10 | Use deliberately unreachable override below | `UNREACHED_OVERRIDE`; no newly successful output | Pass |
| LIVE-11 | Save and reopen both examples, queue | Widget values, seed mode, overrides and output match; only one preview panel per node | Pass |
| LIVE-12 | Open a Phase I-D saved workflow, if available | Manual selections default blank; original result preserved | Pass |
| LIVE-13 | Connect prompt to CREATE in DIRECT mode | Exact ASSEMBLER string arrives at the next prompt input before any intentional rewrite or formatting | Pass |
| LIVE-14 | Duplicate ASSEMBLER; use two seeds; inspect browser console and existing Resolution displays | Independent panels, no extension exceptions, no interference with Resolution | Pass |

### Exact inputs

**Inline example** (LIVE-02 through 04):

```text
A {red|blue|silver} dragon guarding a {castle|cave}.
```

Seed `42`, library blank, manual selections `{"1":2}`. Then use seed `0`.

**Nested choices** (LIVE-05):

```text
{red|{blue|green}} {sun|rain}
```

Seed `42`, library blank, manual selections `{"1":2,"1/a2/1":2}`.

**Escapes and weighted syntax** (LIVE-06):

```text
Literal \{red|blue\}; \__color\__. {3::red|1::blue}
```

Seed `42`, library blank, manual selections blank. This probes whether the
host has accidentally preprocessed our syntax. The expected output is
`Literal {red|blue}; __color__. red`.

**Named collection** (LIVE-07 through 09):

```text
A {3::young|1::elderly} woman with __appearance/hair/color__ hair, wearing __wardrobe/formal__, under __environment/weather__.
```

Seed `42`, library `ASSEMBLER DEMO`, manual selections
`{"2":2,"3":2,"3/w2/1":2}`. Edit `silver` to `copper` in the installed
`appearance/hair/color.txt` while keeping the line order. Queue again with
exactly the same widget values. Compare the library revision displayed in
the breakdown. Restore the exact original bytes from the repository copy
and queue once more; the original revision must return.

**Intentional error** (LIVE-10): use the nested template from LIVE-05 with
manual selections `{"1":1,"1/a2/1":2}`. Restore the valid mapping afterward.
The preview is explicitly last successful execution, not current input or
error status; it may still show the previous success after an error.

## 4. Release disposition

Record the local ComfyUI and frontend versions, test outcomes, any skip
reasons, and any layout or cache defects before release. For LIVE-12, report
not tested if a genuine pre-E1 workflow is unavailable. Do not claim full host
compatibility from the simulated tests. Do not bump the package version until
live acceptance and any fixes are complete. The final release pass will update
the multi-instrument README, release metadata, and compatibility history.

The existing manual override field is deliberately a minimal expert interface.
Graphical pinning, independent named streams, relational entities, recipe editing,
and a live collection browser are outside this acceptance pass.

Made by Wulfgaard Works.  
*Modern technology. Old-fashioned craftsmanship.*
