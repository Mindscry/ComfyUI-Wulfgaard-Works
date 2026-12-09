# Wulfgaard Works — Resolution Instruments v0.6.0
Modern technology. Old-fashioned craftsmanship.

## v0.6 — Refinement & Standardization
- Three exported nodes: Upscale Calculator, Resolution Controller (full existing 15 outputs), and Resolution Controller (Simple) (width, height, resize factor). Simple inherits the full controller, uses its validation and UI payload, and projects the first three outputs. No duplicate model loading. Existing two class IDs, socket order and backend code unchanged. The new Simple class has its own ID; workflows using Full do not change automatically.
- Shared frontend modules in `web/shared/`: `components.js` (DOM components and maker mark), `formatting.js` (number display), `layout.js` (node-local sizing), `settings.js` (host-native preferences) and `wulfgaard_theme.css` (scoped design tokens/styles). Approved PNG copied verbatim into the served web directory; original asset and console pixel maps retained. Brass maker header uses #B49A6C. No changes to user node colors/titles.
- In ComfyUI Settings, look for **Wulfgaard Works** (exact category location depends on frontend). Default dashboard sizing: Adaptive. Also supports toggles for maker emblem, signature, live previews and hiding inactive parameter controls. All settings affect presentation only; Python remains authoritative. Native settings read with a fallback to defaults if unsupported.
- Right-click a Wulfgaard node → Wulfgaard Works layout → Use global preference / Fixed / Auto-Fit / Adaptive / Fit to content now. The override is stored in `node.properties['wulfgaard.layout']` (host serialization must be tested). No dashboard result is serialized. Native graph colors, titles, and linked inputs are unchanged.
- **Fixed:** never automatically resizes after initial node setup; data region scrolls when needed. **Adaptive:** grows on meaningful width/content/policy changes, up to 600 CSS/graph pixels of dashboard height (not total node height); does not auto-shrink. **Auto-Fit:** requests natural content height on changes; can shrink or grow, potentially affecting neighbors. Existing manually enlarged nodes are not forcibly shrunk by Adaptive. Initial saved size is respected as far as host configuration allows; initial display does not shrink. Manual vertical resize is not repeatedly undone while content/policy/width remain stable. Collapsed/pinned nodes are not auto-resized. Fit to content is explicit. Shared header/status and maker footer remain outside the scrolling region, warning count visible in header, detailed warning text in body. Native node layout behavior varies by frontend; verify actual size/scroll behavior, menu visibility, and settings persistence.
- Preserved console stream routing fix: prefer a live original console sharing the wrapped stream's file descriptor. If a non-IO wrapper lacks a descriptor, explicit force-color can use the original TTY. Explicit output streams and ordinary redirects stay intact. No change to artwork. Original logger may not capture the direct ANSI banner, by design. Test without `WULFGAARD_FORCE_COLOR` and re-enable if needed. `NO_COLOR`, `TERM=dumb`, and banner suppression remain supported. Version now 0.6.0; count dynamically 3.
- No dynamic hiding/reordering of outputs, no global execution-error listener (v0.7), no metadata-only new-model verification. Same-name file replacement, indirect loader and mapped-result caveats remain. Live preview invalid-target safeguards unchanged. In Fixed or capped Adaptive mode, detailed information can require scrolling; header shows warning count. Scrolling/zoom interception can vary by ComfyUI renderer.

## Development tests and local QA
From package root: `python -m unittest discover -s tests` and `python -m unittest test_banner` (standard library); `node tests/test_readout.cjs` (optional Node.js). `python tests/browser_smoke.py` is optional and needs Playwright/Chromium in the development environment only. It exercises actual DOM/CSS with inline assets and simulated ComfyUI, not native module serving or real canvas geometry. No Playwright or Node.js is needed to use the package.

- Open old full-controller workflow; verify sockets, values, color, titles. Both original nodes should function exactly as before.
- Compare Simple and Full side by side using 512×512 / Remacri and all three modes. Verify actual width and height, resize factor, live preview and warnings match. Simple has no summary socket; dashboard still has all calculations.
- Check Settings → Wulfgaard Works, toggle preferences, restart browser and verify saved values. Set different node-local policies and save/reopen workflow to test override persistence. Test linked native controls with contextual visibility enabled/disabled.
- Fixed: manually shorten a node and add warnings using a standalone planning workflow; confirm height stays put, header remains visible, and body scrolls without canvas zoom. Adaptive: add warnings and verify bounded growth; manually resize and ensure unchanged content does not repeatedly reset your height. Auto-Fit: change content/warnings and verify both growth and shrinkage. Test Fit to content now, pinned/collapsed nodes, narrow widths, and multiple instances.
- Verify wolf mark, toggle signature/emblem, and check startup banner shows `Resolution v0.6.0 | 3 nodes` (spacing may differ). Remove force-color variable and try automatic detection.
- Review browser F12 errors, save/reload, cached execution, delete/recreate. No actual large model upscale is required to test memory warnings. Use a standalone Load Image + Load Upscale Model + controller graph.

## Prior release notes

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
