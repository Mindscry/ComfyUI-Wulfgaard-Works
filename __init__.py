# Authoritative package release version (without the display prefix "v").
__version__ = "0.10.0"

from .nodes.upscale_calculator import KREAUpscaleCalculator
from .nodes.resolution_controller import KREAResolutionController

from .nodes.resolution_controller_simple import WulfgaardResolutionControllerSimple
from .nodes.assembler import WulfgaardAssembler
from .nodes.assembler_lite import WulfgaardAssemblerLite

NODE_CLASS_MAPPINGS = {
    'KREAStudioUpscaleCalculator': KREAUpscaleCalculator,
    'KREAStudioResolutionController': KREAResolutionController,
    'WulfgaardResolutionControllerSimple': WulfgaardResolutionControllerSimple,
    'WulfgaardAssembler': WulfgaardAssembler,
    'WulfgaardAssemblerLite': WulfgaardAssemblerLite,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    'KREAStudioUpscaleCalculator': 'Upscale Calculator (Wulfgaard)',
    'KREAStudioResolutionController': 'Resolution Controller (Wulfgaard)',
    'WulfgaardResolutionControllerSimple': 'Resolution Controller (Simple)',
    'WulfgaardAssembler': 'ASSEMBLER (Wulfgaard)',
    'WulfgaardAssemblerLite': 'ASSEMBLER (Lite)',
}
# ComfyUI serves JavaScript files from this directory to the browser.
WEB_DIRECTORY = './web'
__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS', 'WEB_DIRECTORY']


# Optional console branding. The mapping is complete before we announce it.
# Keep this separate from node imports: a cosmetic failure must not hide a
# real registration failure or prevent valid nodes from being discovered.
try:
    from .branding import print_banner

    print_banner(
        pack_name="Instruments",
        version=__version__,
        node_count=len(NODE_CLASS_MAPPINGS),
    )
except Exception:
    # Branding is nonessential; leave registration available to ComfyUI.
    pass


# Optional first-start storage. Keep provisioning separate from registration
# and from the read-only composition engine.
try:
    from .storage.bootstrap import initialize_on_startup

    initialize_on_startup()
except Exception as exc:
    import logging

    logging.getLogger("Wulfgaard Works").warning(
        "[Wulfgaard Works] Storage initialization unavailable: %s", exc)
