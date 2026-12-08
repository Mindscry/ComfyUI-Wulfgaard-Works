from .resolution_math import native_scale, resize_factor


class KREAUpscaleCalculator:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "upscale_model": ("UPSCALE_MODEL",),
            "desired_scale": (["1×", "1.25×", "1.5×", "2×", "3×", "4×"],
                              {"default": "2×"}),
        }}

    RETURN_TYPES = ("FLOAT", "FLOAT", "FLOAT", "FLOAT", "STRING")
    RETURN_NAMES = ("resize_factor", "native_scale", "desired_scale",
                    "pixel_multiplier", "summary")
    FUNCTION = "calculate"
    CATEGORY = "KREA Studio/Resolution"
    OUTPUT_NODE = True

    def calculate(self, upscale_model, desired_scale):
        native = native_scale(upscale_model)

        desired = float(desired_scale.rstrip("×"))
        factor = resize_factor(desired, native)
        if not 0.01 <= factor <= 8.0:
            raise ValueError("KREA: Resize factor is outside the native ImageScaleBy range (0.01–8.0).")

        pixels = desired ** 2
        summary = (f"Native: {native:g}× | Target: {desired:g}× | "
                   f"Resize: {factor:.6g} ({factor:.6g}× intermediate) | "
                   f"Final pixels: approximately {pixels:g}×")
        print(f"[KREA Studio] {summary}")
        # Preserve the original output tuple and its socket order.
        result = (factor, native, desired, pixels, summary)

        # UI data is separate from graph outputs. ComfyUI expects each UI
        # field to contain a list (it can merge results across executions).
        payload = {
            "schema_version": 1,
            "kind": "calculator",
            "native_scale": native,
            "desired_scale": desired,
            "resize_factor": factor,
            "pixel_multiplier": pixels,
            "summary": summary,
        }
        return {"result": result, "ui": {"krea_resolution": [payload]}}
