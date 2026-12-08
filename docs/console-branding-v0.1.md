# Wulfgaard Works | Console Branding v0.1

A self-contained startup banner for ComfyUI node packages. The wolf is extracted from my original Wulfgaard Works emblem with a hand-traced alpha mask; the interior retains the original grayscale texture. The terminal maps use eight grayscale levels and 32, 40, or 48 pixels square. The default is 40 pixels (20 rows), rendered with ANSI 24-bit foreground/background colors and Unicode half-blocks. No runtime dependencies beyond Python's standard library.

## Preview before installing

Extract this bundle anywhere and open a terminal in its root (the directory containing `preview_banner.py`). Use your normal Python or ComfyUI's Python executable:

```powershell
python preview_banner.py --size 40
python preview_banner.py --size 32
python preview_banner.py --size 48
```

If running from a terminal that supports ANSI but detects output as redirected, try `python preview_banner.py --size 40 --force-color`. Do not force colors for log files. Sample version and node count are deliberately illustrative; override with `--version`, `--nodes`, `--failed`. This was some crazy trial and error that we eventually sorted by leaning on the shoulders of giants. Thanks, LC.

## Integration

Copy only the `branding/` folder next to the existing node package's `__init__.py`. Do not replace that initializer. After `NODE_CLASS_MAPPINGS` is fully populated, add the following, using your project's actual version variable or metadata source:

```python
try:
    from .branding import print_banner
    print_banner(
        pack_name="Wulfgaard Nodes",
        version=PACKAGE_VERSION,  # replace with the existing version source
        node_count=len(NODE_CLASS_MAPPINGS),
        # failed_count=failed_count,  # only if the loader actually tracks it
    )
except Exception:
    pass  # optional decoration must never stop node loading
```

The `failed_count` argument defaults to None, which omits the status line rather than claiming all nodes loaded without evidence. Call this once after registration. The module does not read your package version automatically, since the existing UPSCALE package's version source was not inspected. Importing it does not print anything. The preview version is not a new version of UPSCALE.

## Output controls (PowerShell)

- `$env:WULFGAARD_NO_BANNER = '1'` disables the banner entirely.
- `$env:NO_COLOR = '1'` switches to plain text (also respects TERM=dumb).
- `$env:WULFGAARD_FORCE_COLOR = '1'` forces ANSI for a known-compatible console when TTY detection fails. NO_COLOR still takes priority.
- Remove a setting with `Remove-Item Env:WULFGAARD_FORCE_COLOR` (or the corresponding variable).

The banner chooses a smaller map or stacked layout when the console is narrow. With redirected stdout or unsupported encoding it uses plain text. Windows console VT support is attempted through the standard library. Actual Windows/ComfyUI terminal behavior still needs a local smoke test; this package was tested in Linux, not in the live node pack. Currently leans on an assumed monospaced font with half-block glyphs and approximately 2:1 character height/width.

## Development-only tooling

`assets/wolf.png` is the transparent isolated master extracted from the supplied emblem, not a new vector logo. `tools/generate_terminal_art.py` regenerates the maps using Pillow (development only):

```powershell
python -m pip install Pillow
python tools/generate_terminal_art.py
python -m unittest -v
```

`branding/wolf_pixels.py` contains the generated data; the runtime does not read PNG files or import Pillow. All nine included unit tests passed in the build environment (dimensions, sizes/alignment, compact mode, plain text, force/disable/no-color behavior, redirected output and failed stream).

Brand: Wulfgaard Works. Brass #B49A6C. Support: https://ko-fi.com/wulfgaard and https://github.com/sponsors/Mindscry.
