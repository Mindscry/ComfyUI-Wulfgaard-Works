"""Compact prompt authoring interface; the full ASSEMBLER owns composition."""
from __future__ import annotations

from .assembler import WulfgaardAssembler


class WulfgaardAssemblerLite:
    @classmethod
    def INPUT_TYPES(cls):
        # Fresh dictionaries: never mutate the full node's interface.
        full = WulfgaardAssembler.INPUT_TYPES()
        fields = full["required"]
        template = dict(fields["template"][1], default="",
                        tooltip="Write a prompt. Enable Wildcard Mode to interpret ASSEMBLER syntax.")
        return {"required": {
            "enable_wildcard_mode": ("BOOLEAN", {"default": False,
                "label_on": "enabled", "label_off": "disabled",
                "tooltip": "Off: literal prompt. On: deterministic wildcard composition."}),
            "template": ("STRING", template),
            "composition_seed": ("INT", dict(fields["composition_seed"][1], lazy=True)),
            "library": ("STRING", dict(fields["library"][1], lazy=True)),
        }, "optional": {
            "manual_selections": ("STRING", dict(full["optional"]["manual_selections"][1], lazy=True)),
        }}

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("prompt",)
    FUNCTION = "compose"
    CATEGORY = WulfgaardAssembler.CATEGORY
    OUTPUT_NODE = True
    DESCRIPTION = "Everyday prompt editor with optional full ASSEMBLER wildcard composition."

    def check_lazy_status(self, enable_wildcard_mode, template, composition_seed=None,
                          library=None, manual_selections=""):
        # Optional inputs omitted from an API prompt use the empty default.
        # ComfyUI uses None for unevaluated linked inputs. An omitted optional
        # input instead takes the default empty string and is not requested.
        if not enable_wildcard_mode:
            return []
        return [name for name, value in (("composition_seed", composition_seed),
                ("library", library), ("manual_selections", manual_selections))
                if value is None]

    @classmethod
    def IS_CHANGED(cls, enable_wildcard_mode=None, library=None, **kwargs):
        # Do not inspect the library when disabled. For a linked/unknown mode,
        # be conservative; it may resolve to an enabled named collection.
        if enable_wildcard_mode is False:
            return "assembler-lite-direct-v1"
        if enable_wildcard_mode is True:
            return WulfgaardAssembler.IS_CHANGED(library=library)
        return float("nan")

    def compose(self, enable_wildcard_mode, template, composition_seed=0,
                library="", manual_selections=""):
        if not enable_wildcard_mode:
            # No parsing, normalization, RNG, override validation or filesystem
            # access. Literal braces/backslashes/whitespace remain untouched.
            return {"result": (template,), "ui": {"wulfgaard_assembler_lite": [
                {"schema_version": 1, "mode": "direct"}]}}
        full = WulfgaardAssembler().compose(template, composition_seed, library,
                                            manual_selections)
        payload = dict(full["ui"]["wulfgaard_assembler"][0], mode="compose")
        return {"result": (full["result"][0],),
                "ui": {"wulfgaard_assembler_lite": [payload]}}
