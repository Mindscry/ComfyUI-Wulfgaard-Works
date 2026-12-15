# ASSEMBLER (Lite) | Phase I-E3

*Chance, with craftsmanship.*

Full instruments for dedicated workflows. Lite instruments for integrated
workflows. Shared engineering underneath both.

## What changes

A second node, `WulfgaardAssemblerLite` (display name `ASSEMBLER (Lite)`),
under Wulfgaard Works / Composition. The full node, core engine, manifest
schema and full preview extension are unchanged. The package version stays
`0.9.2` until I-F. Five instruments should register at startup.

Lite is designed for CREATE 1.2 as an everyday prompt editor. It has one
STRING output (`prompt`). The full node remains the choice for workflows
that need graph-level breakdown and manifest outputs. Lite's diagnostics
remain available in the node, not as separate output sockets.

### OFF (default)

The native multiline editor and `enable_wildcard_mode` toggle are the only
visible widgets on a supported frontend. The output is exactly the authored
string: no wildcard parser, library lookup, RNG, or override validation.
Curly braces, escapes, whitespace, and wildcard markers are literal. Native
ComfyUI dynamic prompts are disabled in both modes. Other downstream nodes
may still intentionally modify the resulting text.

Hidden settings are retained in the workflow. Do not confuse hidden settings
with deleted or disconnected inputs. ComfyUI still performs its own graph
validation and may invalidate cache entries when hidden settings change.
Composition-only linked values are marked lazy; they are requested only in
composition mode. A linked mode itself is unknown until execution, so the
frontend leaves the composition controls available in that case.

### ON

The same text editor becomes the full ASSEMBLER template editor. The native
composition seed, seed control and library field are revealed. Two disclosure
buttons reveal the manual JSON editor and the last successful composition
panel independently. Manual controls and diagnostics start collapsed.
The node grows vertically on disclosure; host minimum sizing still applies.
The buttons and preview do not serialize. Disclosure state and execution
history are temporary UI state; prompt, mode, seed, seed policy, library
and manual selections are native workflow values and must persist.

The preview shows actual last successful composition (last item of a batch),
not a live calculation or guarantee of current widget state. A successful
DIRECT execution clears the old composition display. Errors do not become
new successful previews. All text is displayed literally.

The frontend uses modern native widget visibility and wraps native seed
queue callbacks so the hidden seed should not advance while the local mode
is OFF. It does not rewrite the user's seed policy. On hosts without native
visibility support it leaves ordinary controls visible rather than changing
widget types or deleting values. On hosts without disclosure/DOM support,
composition fields remain available when enabled but the preview is absent.
Actual behavior in the installed frontend requires live acceptance; no
cross-version rendering support is claimed from mock tests.

## Automated regression

Run from the repository root after extracting the overlay (including I-E2
acceptance files if they have not already been installed):

```powershell
python -m unittest discover -s tests -p "test_assembler_lite.py" -v
node tests/test_assembler_lite.cjs
python -m unittest discover -s tests
python -m unittest test_banner
node tests/test_assembler_preview.cjs
node tests/test_readout.cjs
```

The Python tests check the real shared adapter, including direct bypass,
exact enabled parity, library edits, errors, cache policy and lazy requests.
JavaScript tests use native-widget and DOM doubles. They check visibility,
serialization identity, size adjustment, mode restoration, seed callback
suppression, disclosure and independent previews. Neither is a real host
layout or scheduler test. The existing registration assertions are updated
for five nodes, not loosened.

## Live gate (I-E3)

Restart the Python backend, hard refresh the browser, add a fresh
ASSEMBLER (Lite) node, and inspect the browser console. Do not replace the
full node in the old example workflows. All items below are pending local
acceptance.

| ID | Test | Expected |
|---|---|---|
| LITE-01 | Fresh node, mode OFF | One editable multiline prompt, one toggle, one STRING output; no seed, library, manual or preview controls taking up editor space. Full node still present. |
| LITE-02 | Literal prompt with braces and missing wildcard | Exact string on downstream text display; no preprocessing. |
| LITE-03 | Mode ON, enter invalid library and malformed manual JSON; turn OFF and queue | Literal prompt returned; no ASSEMBLER error. Turning ON again with invalid settings produces the appropriate error. |
| LITE-04 | ON; use inline fixture below | Exact same result as full node at seed 42. |
| LITE-05 | ON; use named library fixture below | Exact same result as full node at seed 42. |
| LITE-06 | Open and close manual and preview controls, toggle ON/OFF repeatedly, resize | No accumulating height drift, overlapping DOM controls, or shrinking direct editor. Text remains editable and scrollable. |
| LITE-07 | With native seed control randomize or increment, toggle OFF and queue twice | Composition seed and policy unchanged. Toggle ON and queue: native seed behavior resumes. Test both before/after generate settings if available. |
| LITE-08 | Save/reopen in both modes, duplicate, refresh | Mode, prompt, seed, policy, library and JSON restored; no duplicate helper widgets. Disclosure starts collapsed; no stale preview presented as live. |
| LITE-09 | Duplicate Lite nodes, one OFF and one ON; retain a full node | Independent widgets and outputs; existing full preview and resolution dashboards unaffected. |
| LITE-10 | Connect Lite to CREATE's first prompt consumer, bypass creative/thematic rewrites | Exact direct and composed strings arrive downstream; image workflow runs in both modes. |
| LITE-11 | Inspect Parameters sidebar and canvas, including the renderer you actually use | Hidden controls do not occupy primary prompt space; toggle works from supported editing surfaces. Record host/frontend versions and any renderer-specific discrepancy. |
| LITE-12 | ON, queue successful composition, then submit unreachable override; OFF and queue | Error is not a new successful preview; direct output works and old composition is cleared on successful OFF execution. |
| LITE-13 | Optional linked composition-only values, if available | OFF does not request lazy upstream values from Lite; ON requests them. Host graph validation still applies. |

For LITE-02, use the literal text below, including the invalid syntax:

```text
A {red|blue} dragon, __missing__, {unclosed
```

For LITE-04, use `A {red|blue|silver} dragon guarding a {castle|cave}.`,
seed 42 fixed, blank library, manual selections `{"1":2}`. Expected:
`A blue dragon guarding a castle.` Turn OFF and the exact template should
pass through; turn ON and the result should return.

For LITE-05, restore the I-E2 demonstration collection and use:

```text
A {3::young|1::elderly} woman with __appearance/hair/color__ hair, wearing __wardrobe/formal__, under __environment/weather__.
```

Seed 42 fixed, library `ASSEMBLER DEMO`, manual selections
`{"2":2,"3":2,"3/w2/1":2}`. Expected:
`A young woman with silver hair, wearing a white suit, under snow.`

For LITE-12, use `{red|{blue|green}} {sun|rain}`, seed 42 fixed, blank
library, and `{"1":2,"1/a2/1":2}`. Expected `green sun`. Then change the
mapping to `{"1":1,"1/a2/1":2}`; expect `UNREACHED_OVERRIDE`. Toggle OFF
without changing the mapping; the original template must pass through.

## Design principle for Phase II+

The interface should translate creative intent into mathematical instructions.
Advanced users should always retain the ability to inspect, understand and
edit those instructions. Complexity available, never mandatory.

A user should not need to understand probability normalization, recursive
traversal or hierarchical decision addresses to say: keep this character;
make these outfits equally likely; rain should be twice as common as
sunshine; this equipment belongs to this character; randomize everything
else. Those are future graphical/relational design goals, not claims about
features shipped in Phase I.

Simple by design. Sophisticated by construction.
You're welcome to look under the hood. Bring a math book.

Made by Wulfgaard Works.  
*Modern technology. Old-fashioned craftsmanship.*
