
from .upscale_calculator import KREAUpscaleCalculator

NODE_CLASS_MAPPINGS = {
    "KREAStudioUpscaleCalculator": KREAUpscaleCalculator,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "KREAStudioUpscaleCalculator": "Upscale Calculator (KREA Studio)",
}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
