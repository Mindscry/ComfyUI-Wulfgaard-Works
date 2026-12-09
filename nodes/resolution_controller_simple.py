"""Compact public socket interface over the full, authoritative controller."""
from .resolution_controller import KREAResolutionController


class WulfgaardResolutionControllerSimple(KREAResolutionController):
    # Inputs, category, validation, UI payload and OUTPUT_NODE are inherited.
    RETURN_TYPES = KREAResolutionController.RETURN_TYPES[:3]
    RETURN_NAMES = KREAResolutionController.RETURN_NAMES[:3]

    def calculate(self, image, upscale_model, resolution_mode,
                  target_scale, target_megapixels, target_long_edge,
                  prompt=None, unique_id=None):
        response = super().calculate(
            image, upscale_model, resolution_mode, target_scale,
            target_megapixels, target_long_edge, prompt, unique_id,
        )
        # A new result dictionary leaves the full response and UI payload intact.
        return {**response, "result": response["result"][:3]}
