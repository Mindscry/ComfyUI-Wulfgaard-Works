# KREA Studio custom nodes v0.2

No additional dependencies.

The existing calculator retained its identifier, widgets and socket order. The new Resolution Controller accepts the original IMAGE and the same UPSCALE_MODEL as the native model upscaler.

Connect target_width and target_height to native Upscale Image (not Upscale Image By), select lanczos and crop disabled. Connect the native model-upscaled IMAGE to that resize node. Use only the selected resolution mode's widget; the others are ignored. The summary prints to console or can be wired to a text display. Queue a controller-only workflow to plan without executing the image upscaler.

- Megapixels are per image, decimal; buffer estimate is RGB float32 for the entire intermediate batch only, not peak memory.
- The resize factor is nominal before rounding dimensions.
- Target edges are limited to 16384 as a package policy, not a guarantee of memory safety.

No JavaScript yet. Model inspection happens at execution.

From the package directory run `python -m unittest discover -s tests` for dependency-free tests with mock image/model descriptors.

Live ComfyUI integration still requires testing.

No license selected yet; development package, not a public release. Need to read and understand modern licensing- I haven't read one in like 15 years.

(This is snowballing; I might want to consider a rebrand away from "KREA" because my math would work fine on anything.)