from .nodes.upscale_calculator import KREAUpscaleCalculator
from .nodes.resolution_controller import KREAResolutionController

NODE_CLASS_MAPPINGS = {
    'KREAStudioUpscaleCalculator': KREAUpscaleCalculator,
    'KREAStudioResolutionController': KREAResolutionController,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    'KREAStudioUpscaleCalculator': 'Upscale Calculator (KREA Studio)',
    'KREAStudioResolutionController': 'Resolution Controller (KREA Studio)',
}
# ComfyUI serves JavaScript files from this directory to the browser.
WEB_DIRECTORY = './web'
__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS', 'WEB_DIRECTORY']
