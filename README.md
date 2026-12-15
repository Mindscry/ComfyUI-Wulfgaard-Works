# Wulfgaard Works — Creative Instruments

*Modern technology. Old-fashioned craftsmanship.*

Model-agnostic instruments for ComfyUI: deterministic prompt composition, resolution planning and intelligent upscale control. No additional runtime Python packages required.

## Instruments

[What’s new in v0.10.0](docs/releases/v0.10.0.md)

| Instrument | Purpose |
| --- | --- |
| ASSEMBLER (Wulfgaard) | Dedicated deterministic wildcard composition with selection breakdown and JSON manifest. |
| ASSEMBLER (Lite) | Everyday prompt editor with optional wildcard composition. |
| Upscale Calculator (Wulfgaard) | Automatically calculates the resizing factor for a desired enlargement. |
| Resolution Controller (Simple) | Intelligent resolution targeting with three essential output connections. |
| Resolution Controller (Wulfgaard) | Full resolution control with fifteen output connections for advanced workflows and diagnostics. |

## Installation

Install Wulfgaard Works from the ComfyUI Registry when available, or clone this repository into your ComfyUI `custom_nodes` directory:

```bash
git clone https://github.com/Mindscry/ComfyUI-Wulfgaard-Works.git
```

Restart ComfyUI and refresh your browser. Instruments are available under **Wulfgaard Works / Composition** and **Wulfgaard Works / Resolution**.

Do not install legacy ComfyUI-KREA-Studio packages alongside this package; they share internal node identifiers.

## ASSEMBLER — Structured prompt composition

*Chance, with craftsmanship.*

Compose prompts with inline choices, relative probability weights, nested wildcard references and an independent composition seed. Pin individual decisions manually and inspect the selection trace. The full instrument is designed for dedicated procedural workflows; Lite defaults to an ordinary prompt textbox and reveals composition controls when Wildcard Mode is enabled. Both share the same deterministic engine.

### Quick start

1. Add ASSEMBLER (Wulfgaard), or ASSEMBLER (Lite) with Wildcard Mode enabled.
2. Enter `A {red|blue|silver} dragon guarding a {castle|cave}.`
3. Leave the library blank, choose seed `42` with control after generate **fixed**, and enter `{"1":2}` in `manual_selections` (expand the manual editor in Lite).
4. Queue the node. The result is `A blue dragon guarding a castle.` Connect the prompt to any compatible STRING input.

Use the dedicated composition seed independently of your image-generation seed. No image model is required to execute composition. The selection panel shows the last successful execution, not a live prediction.

### Starter collections

On first startup, Wulfgaard Works provisions two original starter collections under the configured ComfyUI user directory. Existing libraries are never overwritten; deliberately deleted samples are not reinstalled.

| Collection | Contents |
| --- | --- |
| ASSEMBLER DEMO | Three small lists for tutorials and reproducibility. |
| ASSEMBLER ESSENTIALS | 36 TXT files, 1,020 entries, including 30 complete portrait, landscape and science-fiction templates. |

**Choose a library explicitly.** A blank library field means inline-only composition; ASSEMBLER does not search across installed collections. The current library field is a text entry, not a dropdown.

Set the library field to `ASSEMBLER ESSENTIALS` and try `__templates/science-fiction__`, `__templates/portrait__` or `__templates/landscape__`. Browse the [Essentials inventory](example_libraries/ESSENTIALS.md), add your own UTF-8 TXT collections, and combine references in your own prompts.

Read the [ASSEMBLER user and technical guide](docs/ASSEMBLER.md) for supported syntax, overrides, reproducibility and limits. See [Storage and starter libraries](docs/ASSEMBLER-STORAGE.md) for library locations and restoration. Relational records, globbing, multiple-selection syntax and a graphical library editor are not part of this release.

## Resolution Instruments

Resolution Instruments simplify image enlargement by detecting the native scale of an upscaling model and calculating dimensions and resizing factors for the desired output.

![Wulfgaard Works Resolution Instruments](docs/images/resolution-controller-simple.png)

- Automatic native model scale detection.
- Scale, megapixel and longest-edge resolution targeting.
- Interactive resolution dashboards, proportional diagrams and live calculation previews using previously inspected source and model information.
- Intermediate image tensor estimates and processing advisories.
- Configurable dashboard sizing, global preferences and per-node layout overrides.
- Compatibility with native ComfyUI image upscaling and resizing nodes.

### Quick start

1. Add Load Image and Load Upscale Model.
2. Connect both to Resolution Controller (Simple).
3. Select your desired resolution mode and target.
4. Connect the model and source image to ComfyUI's native Upscale Image (using Model) node.
5. Connect the resulting image to the native Upscale Image node.
6. Connect the controller's target_width and target_height outputs to the corresponding resizing inputs.
7. Disable cropping, connect the resulting image to Preview Image or Save Image, and execute the workflow.

The controller calculates the required dimensions automatically. It does not perform image enlargement itself.

### Resolution modes and preferences

- **Scale:** Specify an enlargement or reduction multiplier.
- **Megapixels:** Target an approximate total pixel count while preserving aspect ratio.
- **Long Edge:** Specify the desired length of the longest image dimension.

Open ComfyUI Settings and locate Wulfgaard Works. Resolution preferences include Fixed, Adaptive and Auto-Fit dashboard sizing; manufacturer emblem and signature visibility; live calculation previews; and context-sensitive parameter controls. Individual Resolution instruments can override the global layout preference through their context menu.

### Important considerations

Live resolution previews are conditional estimates based on previously executed inputs. Execute the workflow to verify current calculations. Model scale is determined from the loaded model descriptor, never inferred from its filename.

Intermediate memory estimates represent a single uncompressed RGB float32 image tensor for the entire batch; they do not predict peak RAM or VRAM consumption. The controller supports target dimensions up to 16,384 pixels per edge, not a guarantee that a particular model or hardware configuration can process images of that size. Indirect dependencies, subgraphs and older frontend versions may limit live-preview and dashboard functionality.

## Example workflows

Use ComfyUI's workflow template browser or download the JSON directly. All examples use native ComfyUI nodes and Wulfgaard Works instruments. No other custom node packs are required. ASSEMBLER examples run without image models; select your own source image and installed upscale model for the resolution examples.

| Workflow | Description |
| --- | --- |
| [ASSEMBLER — Inline](example_workflows/assembler-inline.json) | Inline choices and manual selection. |
| [ASSEMBLER — Library](example_workflows/assembler-library.json) | Nested library entries, weights and overrides. |
| [ASSEMBLER Lite — Essentials](example_workflows/assembler-lite.json) | Complete scene composition with a toggleable prompt editor. |
| [Upscale Calculator](example_workflows/upscale-calculator.json) | Automatic resizing after model-based enlargement. |
| [Resolution Controller — Simple](example_workflows/resolution-simple.json) | Streamlined resolution targeting for everyday workflows. |
| [Resolution Controller — Advanced](example_workflows/resolution-advanced.json) | Standalone resolution planning and diagnostic information. |

## Compatibility and development

See [Compatibility & Validation](docs/compatibility.md) for tested environments and distribution details. [Release notes](docs/releases/v0.10.0.md) record this release; [development history](docs/development-history.md) retains earlier Resolution Instruments architectural work. Automated regression tests (run from the source repository):

```bash
python -m unittest discover -s tests
python -m unittest test_banner
node tests/test_readout.cjs
node tests/test_assembler_preview.cjs
node tests/test_assembler_lite.cjs
```

Node.js is required only for JavaScript development tests, not normal operation. Tests and development utilities are excluded from the Registry distribution.

## Acknowledgments

- [ComfyUI](https://github.com/Comfy-Org/ComfyUI) — The extensible platform upon which these instruments are built.
- [Lonecat's LC123 Nodes](https://github.com/lonecatone23/ComfyUI_LC123_nodes) — Inspiration for console branding, image diagnostics, and terminal compatibility techniques.

Wulfgaard Works appreciates the developers whose open-source contributions make the ComfyUI ecosystem possible.

## License

Copyright © 2026 Wulfgaard.

This software is distributed under the GNU General Public License v3.0 (GPL-3.0-only). See [LICENSE](LICENSE) for the complete license terms.

The software is provided without warranty. The Wulfgaard Works name and maker's mark do not imply endorsement of independently modified distributions.

## Support the Workshop

If these instruments improve your creative workflow, consider supporting continued development.

- [Ko-fi](https://ko-fi.com/wulfgaard)
- [GitHub Sponsors](https://github.com/sponsors/Mindscry)

---

**Made by Wulfgaard Works.**

EST. 2005
