from .preview_context import direct_loader_context
from .resolution_math import native_scale, resize_factor


class KREAUpscaleCalculator:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "upscale_model": ("UPSCALE_MODEL",),
            "desired_scale": (["1×", "1.25×", "1.5×", "2×", "3×", "4×"],
                              {"default": "2×"}),
        }, "hidden": {"prompt": "PROMPT", "unique_id": "UNIQUE_ID"}}

    RETURN_TYPES = ("FLOAT", "FLOAT", "FLOAT", "FLOAT", "STRING")
    RETURN_NAMES = ("resize_factor", "native_scale", "desired_scale",
                    "pixel_multiplier", "summary")
    FUNCTION = "calculate"
    CATEGORY = "Wulfgaard Works/Resolution"
    OUTPUT_NODE = True

    def calculate(self, upscale_model, desired_scale, prompt=None, unique_id=None):
        native = native_scale(upscale_model)

        desired = float(desired_scale.rstrip("×"))
        factor = resize_factor(desired, native)
        if not 0.01 <= factor <= 8.0:
            raise ValueError("Wulfgaard: Resize factor is outside the native ImageScaleBy range (0.01–8.0).")

        pixels = desired ** 2
        summary = (f"Native: {native:g}× | Target: {desired:g}× | "
                   f"Resize: {factor:.6g} ({factor:.6g}× intermediate) | "
                   f"Final pixels: approximately {pixels:g}×")
        print(f"[Wulfgaard Works] {summary}")
        # Preserve the original output tuple and its socket order.
        result = (factor, native, desired, pixels, summary)

        # UI data is separate from graph outputs. ComfyUI expects each UI
        # field to contain a list (it can merge results across executions).
        payload = {
            "schema_version": 1,
            "kind": "calculator",
            "loader_context": direct_loader_context(prompt, unique_id, "calculator"),
            "settings": {"desired_scale": desired_scale},
            "native_scale": native,
            "desired_scale": desired,
            "resize_factor": factor,
            "pixel_multiplier": pixels,
            "summary": summary,
        }
        return {"result": result, "ui": {"krea_resolution": [payload]}}
