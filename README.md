# Wulfgaard Works — Resolution Instruments v0.5.1
Modern technology. Old-fashioned craftsmanship.

## Installation / migration from KREA Studio v0.4
1. Stop ComfyUI. Back up your existing `ComfyUI-KREA-Studio` package outside `custom_nodes`.
2. Remove the old package directory from `custom_nodes` before installing the new `ComfyUI-Wulfgaard-Works` folder. Do not run both: they intentionally register the same internal node IDs.
3. Restart the backend and hard-refresh the browser (Ctrl+F5). Existing graphs retain their IDs, sockets, widget order, and user titles/colors. Old saved display titles may remain; rename manually if desired. No extra dependencies or build step.

## v0.5.1 — Console branding integration
- Root `__init__.py` owns `__version__`, the authoritative runtime version. After constructing both mapping dictionaries, it calls the optional banner with the current mapping count. This is the number of exported node identifiers, not a confirmation that the host has completed registration. There is no failure tracker, so no failure count is reported.
- The approved `branding/` module and its embedded pixel maps are unchanged. No new runtime dependencies. If branding import or rendering fails, node mappings remain available.
- Use `python preview_banner.py --version 0.5.1 --nodes 2 --size 40` from the package root to preview the artwork. The standalone preview is a development utility with illustrative defaults (including a sample failure count); the live banner does not report untracked failures. The preview's default pack label differs from the live package label, `Resolution`.
- For the exact live banner, start ComfyUI normally. If the host redirects stdout, a plain-text banner is expected. In a known ANSI-compatible terminal only, set `$env:WULFGAARD_FORCE_COLOR = '1'` before launching ComfyUI. `NO_COLOR` and `TERM=dumb` take precedence; `WULFGAARD_NO_BANNER=1` suppresses output entirely. Remove temporary environment variables after testing.
- `assets/wolf.png`, `tools/generate_terminal_art.py`, `preview_banner.py`, `test_banner.py` and the original Marketing documentation/preview images under `docs/` are development resources. Pillow is only needed to regenerate pixel maps, never at startup. Do not regenerate approved art just to install this package.
- Run `python -m unittest discover -s tests`, `python -m unittest -v test_banner`, and optionally `node tests/test_readout.cjs` from the package root. Windows ComfyUI startup still requires a local smoke test.

## What's new in v0.5 (unchanged)
- Model-agnostic Wulfgaard Works display names, categories, console text, and scoped gunmetal/ivory/brass stylesheet. Legacy internal IDs, CSS class names and extension ID intentionally retained for compatibility. No code changes node colors or titles.
- Two hidden backend inputs (`PROMPT`, `UNIQUE_ID`) supply the submitted graph context. `nodes/preview_context.py` extracts only the IDs and selected string values of directly connected native Load Image / Load Upscale Model nodes. The actual scale and dimensions still come from Python's model/tensor objects. No filename-based scale detection.
- `settings` and `loader_context` are additive fields in schema v1; existing result tuples and public sockets are unchanged.
- `web/resolution_readout.js`: local per-instance state and a 250 ms lightweight observation interval while attached to a graph. No network calls, model loading or new backend routes; interval is cleared on removal. UI state is not serialized.
- Last backend result is historical. Live estimate uses the last executed source/model, conditional on unchanged direct loader selections, and requires re-execution to verify. Changed loader/connection suppresses model-derived data. Linked controls, indirect loaders, mapped results or missing context fall back to historical results (not live). Same-name file replacement is not detected. Subgraphs or unusual graph APIs may fall back too.
- Target validation preview checks limits before queue, with the same ties-to-even rounding as Python. Backend hard limit of 16384 pixels per target edge remains authoritative. Advisory is not a peak-memory estimate or execution guard. If only model changes, target-edge validation can still use last source dimensions, explicitly conditional.
- Context-sensitive widgets are hidden only when the frontend exposes the modern native visibility interface; never change types, values, input links or serialization. Linked widgets and unsupported frontends remain untouched. Existing custom title and node color overrides remain native. New panel heights 355/515; saved sizes may still scroll.
- Runtime errors outside local preview checks remain in ComfyUI's error UI. No global execution-error listener is installed: node IDs may collide across workflows, and incorrectly routing another workflow's error is worse than a conservative historical label. No metadata-only full verification before execution.

## Learning map
`nodes/preview_context.py`: read only submitted graph metadata. `planPreview` in JS: conditional arithmetic; never supplies sockets. `roundEven`: Python-compatible midpoint rounding. `refresh`: compares observed selection signature and chooses a display state. `contextualControls`: feature detection and ownership of visibility changes. `node.onRemoved`: lifecycle cleanup. `web/wulfgaard_theme.css`: design tokens, status colors and maker signature.

## Tests
From package root: `python -m unittest discover -s tests`, optional `node tests/test_readout.cjs`. Python and JS use simulated model/tensor/frontend objects. JS tests cover live preview, stale and invalid states, widget visibility, independent instances, geometry, and removal cleanup. Live ComfyUI testing still required.

### Integration checklist
Use a standalone planning graph (Load Image + Load Upscale Model + controller) first; avoid running an expensive model just to test a warning.
- Open old workflow. Verify original connections, custom titles/colors and node IDs. Queue once.
- With 512×512 and Remacri 4×, change target Scale from 2 to 1.5 without queueing; target 768×768, factor .375, labeled estimate. Switch mode to Megapixels 4; expect 2000×2000. Long Edge 3840 -> 3840×3840. Queue to compare to Python and A/B output.
- Switch model dropdown to RealESRGAN 2× without queueing; old model numbers disappear. Queue standalone to verify native 2×, then change target again.
- With 5442×1530 and Remacri, queue target scale 1 in standalone graph. Change scale to 4 without queueing: invalid 21768×6120 warning; Python still rejects if queued. Change to .25: expect 1360×382, 1.599 GB intermediate estimate. Change image dropdown: stale state. Test changed image/model while queued if feasible.
- Verify linked controls remain available, inactive controls hide only where supported, and all values persist after save/reload. Test cached runs, multiple nodes, deletion/recreation, and F12 console. Try custom node color override. Check panel sizing.

Made by Wulfgaard Works.

References: https://docs.comfy.org/custom-nodes/js/javascript_hooks ; https://github.com/Comfy-Org/ComfyUI_frontend/blob/main/src/lib/litegraph/src/widgets/BaseWidget.ts ; https://github.com/Comfy-Org/ComfyUI/blob/master/execution.py

Development package; public distribution license not yet selected.
