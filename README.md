# Wulfgaard Works — Resolution Instruments

*Modern technology. Old-fashioned craftsmanship.*

Model-agnostic resolution planning and intelligent upscale control for ComfyUI.

Resolution Instruments simplify image enlargement by automatically detecting the native scale of an upscaling model and calculating the dimensions and resizing factors needed to achieve your desired output.

## Instruments

| Instrument | Purpose |
|---|---|
| Upscale Calculator | Automatically calculates the resizing factor for a desired enlargement. |
| Resolution Controller (Simple) | Intelligent resolution targeting with three essential output connections. |
| Resolution Controller (Wulfgaard) | Full resolution control with fifteen output connections for advanced workflows and diagnostics. |

## Features

- Automatic native model scale detection.
- Scale, megapixel and longest-edge resolution targeting.
- Interactive resolution dashboards.
- Live calculation previews using previously inspected source and model information.
- Proportional source, intermediate and target resolution diagrams.
- Intermediate image tensor estimates and processing advisories.
- Configurable dashboard sizing.
- Global preferences and individual node layout overrides.
- Compatibility with native ComfyUI image upscaling and resizing nodes.

No additional Python packages are required.

![Wulfgaard Works Resolution Instruments](docs/images/resolution-controller-simple.png)

## Installation

### Manual installation

Clone this repository into your ComfyUI `custom_nodes` directory:

```bash
git clone https://github.com/Mindscry/ComfyUI-Wulfgaard-Works.git
```

Restart ComfyUI and refresh your browser.

The instruments are available under **Wulfgaard Works / Resolution** in the node menu.

Do not install legacy ComfyUI-KREA-Studio packages alongside this package, as they share internal node identifiers.

## Quick Start

1. Add Load Image and Load Upscale Model.
2. Connect both to Resolution Controller (Simple).
3. Select your desired resolution mode and target.
4. Connect the model and source image to ComfyUI's native Upscale Image (using Model) node.
5. Connect the resulting image to the native Upscale Image node.
6. Connect the controller's target_width and target_height outputs to the corresponding resizing inputs.
7. Disable cropping, connect the resulting image to Preview Image or Save Image, and execute the workflow.

The controller calculates the required dimensions automatically. It does not perform the image enlargement itself.

## Example Workflows

Ready-to-use examples are included with Wulfgaard Works and can be accessed through ComfyUI's workflow template browser or downloaded directly below.

| Workflow | Description |
|---|---|
| [Upscale Calculator](example_workflows/upscale-calculator.json) | Automatic resizing after model-based enlargement. |
| [Resolution Controller — Simple](example_workflows/resolution-simple.json) | Streamlined resolution targeting for everyday workflows. |
| [Resolution Controller — Advanced](example_workflows/resolution-advanced.json) | Standalone resolution planning and diagnostic information. |

All examples use native ComfyUI nodes and Wulfgaard Works instruments. No additional custom node packs are required.

Select your own source image and an installed upscale model before execution.

## Resolution Modes

- **Scale:** Specify an enlargement or reduction multiplier.
- **Megapixels:** Target an approximate total pixel count while preserving aspect ratio.
- **Long Edge:** Specify the desired length of the longest image dimension.

## Preferences

Open ComfyUI Settings and locate Wulfgaard Works.

Available preferences include:

- Fixed, Adaptive and Auto-Fit dashboard sizing.
- Manufacturer emblem and signature visibility.
- Live calculation previews.
- Context-sensitive parameter controls.

Individual instruments can override the global layout preference through their context menu.

## Important Considerations

Live previews are conditional estimates based on previously executed inputs. Execute the workflow to verify current calculations.

Model scale is determined from the loaded model descriptor, never inferred from its filename.

Intermediate memory estimates represent a single uncompressed RGB float32 image tensor for the entire batch. They do not predict peak RAM or VRAM consumption.

The controller supports target dimensions up to 16,384 pixels per edge. This is not a guarantee that a particular model or hardware configuration can process images of that size.

Indirect dependencies, subgraphs and older ComfyUI frontend versions may limit live-preview and dashboard functionality.

See [Compatibility & Validation](docs/compatibility.md) for tested environments and distribution validation details.

## Development

Development history and architectural notes are available in the [documentation](docs/development-history.md).

Automated regression tests:

```bash
python -m unittest discover -s tests
python -m unittest test_banner
node tests/test_readout.cjs
```

Node.js is required only for the JavaScript development tests, not normal operation.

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