# Wulfgaard Works | Console branding

The startup banner uses embedded grayscale pixel maps at 32, 40 or 48 pixels square, rendered with ANSI true color and Unicode half-blocks. The default map is 40 pixels (20 terminal rows). Rendering requires only the Python standard library. The frontend emblem is served separately from `web/shared/wolf.png`.

## Preview

From the package root, run `python preview_banner.py --version 0.7.1 --nodes 3 --size 40`. The preview uses illustrative pack and status labels; launch ComfyUI for the actual registration banner.

## Output controls

- `WULFGAARD_NO_BANNER=1`: disable the console banner.
- `NO_COLOR` or `TERM=dumb`: plain text output.
- `WULFGAARD_FORCE_COLOR=1`: force ANSI output in a compatible terminal; `NO_COLOR` still takes priority.

Narrow terminals select a smaller map or stacked layout. Redirected output normally uses plain text. Windows virtual terminal support is attempted through the standard library.

## Artwork maintenance

The original image-to-pixel-map generator, source artwork and historical preview graphics are maintained in GLYPH. `branding/wolf_pixels.py` remains the approved embedded console data. GLYPH and Pillow are not runtime dependencies.

## Tests

Run `python -m unittest test_banner` and `python -m unittest discover -s tests` from the package root. Verify the live banner and frontend emblem in ComfyUI.

Made by Wulfgaard Works.
