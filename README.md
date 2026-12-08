# KREA Studio custom nodes v0.4 — visual dashboards

## Installation
Stop ComfyUI. Back up v0.3 outside custom_nodes. Replace package files in the existing ComfyUI-KREA-Studio directory (preserve local .git metadata if applicable). Restart ComfyUI and hard refresh the browser (Ctrl+F5). This is a full standalone package; no earlier ZIP or patch is required. No extra runtime dependencies, npm, or build step.

## What's changed
Both Python nodes, their payloads, registration IDs, socket order, shared math and backend tests are unchanged from v0.3. The frontend now displays metric tiles, a prominent target or resize factor, a proportional SVG diagram, and controller advisories. All panels remain display-only and non-serialized. A single scoped CSS stylesheet is loaded relative to the JS module URL, once per page. No global prototype edits or polling.

- `web/resolution_readout.js`: DOM structure, payload validation, numeric formatting, SVG diagram, ComfyUI hooks, panel height/width defaults.
- `web/resolution_dashboard.css`: colors (custom properties), typography, spacing, borders, grid layout, SVG styling. Selectors apply only inside `.krea-dashboard`.
- `tests/test_readout.cjs`: frontend test doubles for the extension lifecycle, payload rejection, independent instances, proportional geometry and advisory styles.

### Design notes
SVG rectangles use one drawing scale across all three stages, preserving both relative dimensions and individual aspect ratios. The calculator has no image input and depicts normalized square reference canvases, not actual dimensions. The controller uses actual source dimensions and calculated intermediate/target dimensions; it does not measure downstream output. Numbers are rounded for readability only; sockets retain full Python precision. The controller flags the backend's additional advisories in amber. The memory estimate is a single RGB float32 intermediate tensor for the whole batch; it is not a peak-memory estimate or an execution guard. Native resolution widgets remain visible intentionally; hiding linked or serialized widgets requires live compatibility testing. The mode displayed refers to the last backend result, not a changed widget value. All three target inputs are still present; only the selected mode is used by Python.

## Test Process (Note for G.H.)
Run `python -m unittest discover -s tests` from the package folder. Optional JS tests: `node tests/test_readout.cjs` (Node.js only needed for tests). Real browser layout was additionally checked in a standalone Chromium harness with a simulated ComfyUI app and stylesheet loaded from a data URL; this does not verify the actual ComfyUI static file route or node geometry. Live integration remains required.

1. Open workflow and queue both nodes; verify all sockets still work and CSS loads.
2. Remacri 4× → 1.5×: calculator factor 0.375; normalized diagram sizes 1:4:1.5.
3. 512×512 → 3840 long edge, Remacri: controller target 3840×3840, intermediate 2048×2048, factor 1.875.
4. Test portrait and ultrawide inputs; compare diagram orientation and scale with dimensions.
5. RealESRGAN 2× → 4×: factor 2. Test same-scale and downsample modes too.
6. For a memory advisory, test the controller standalone with Load Image and Load Upscale Model but no actual upscale node. Avoid expensive processing merely to exercise a warning. Example: batch 2 of 2728×1536 with native 4× gives 1.609 GB estimate.
7. Change a target without queueing: last result must remain explicitly not live. Queue to update. Test unchanged cached runs, independent instances, save/reopen, resize and collapse/expand.
8. Check F12 browser console and Network tab for JS/CSS load failures. Python console diagnoses backend errors. If styling fails, summary socket remains available. No live upstream detection yet; v0.5 research.

Use original IMAGE and model as controller inputs; connect explicit target_width and target_height to native Upscale Image (Lanczos, crop disabled). Target edge policy (16384) and advisory threshold (1 GB) remain unchanged. No distribution license selected yet; development package, not public release.

References: https://docs.comfy.org/custom-nodes/js/javascript_hooks ; https://github.com/Comfy-Org/ComfyUI_frontend/blob/main/src/lib/litegraph/src/widgets/BaseWidget.ts
