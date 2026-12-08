
import math


class KREAUpscaleCalculator:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "upscale_model": ("UPSCALE_MODEL",),
            "desired_scale": (
                ["1×", "1.25×", "1.5×", "2×", "3×", "4×"],
                {"default": "2×"}
            ),
        }}

    RETURN_TYPES = (
        "FLOAT", "FLOAT", "FLOAT", "FLOAT", "STRING"
    )

    RETURN_NAMES = (
        "resize_factor",
        "native_scale",
        "desired_scale",
        "pixel_multiplier",
        "summary"
    )

    FUNCTION = "calculate"
    CATEGORY = "KREA Studio/Resolution"
    OUTPUT_NODE = True

    def calculate(self, upscale_model, desired_scale):
        try:
            native = float(upscale_model.scale)
        except (AttributeError, TypeError, ValueError,
                OverflowError) as exc:
            raise ValueError(
                "KREA: Model has no readable native scale."
            ) from exc

        if not math.isfinite(native) or native <= 0:
            raise ValueError(
                "KREA: Native model scale must be finite and positive."
            )

        desired = float(desired_scale.rstrip("×"))
        factor = desired / native

        if not 0.01 <= factor <= 8.0:
            raise ValueError(
                "KREA: Resize factor is outside the native "
                "ImageScaleBy range (0.01–8.0)."
            )

        pixels = desired ** 2

        summary = (
            f"Native: {native:g}× | Target: {desired:g}× | "
            f"Resize: {factor:.6g} ({factor:.6g}× intermediate) | "
            f"Final pixels: approximately {pixels:g}×"
        )

        print(f"[KREA Studio] {summary}")

        return (factor, native, desired, pixels, summary)
