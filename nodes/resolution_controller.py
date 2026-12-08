from .preview_context import direct_loader_context
from .resolution_math import (
    native_scale, resize_factor, megapixels, buffer_gb, dimensions,
)


class KREAResolutionController:
    @classmethod
    def INPUT_TYPES(cls):
        return {'required': {
            'image': ('IMAGE',),
            'upscale_model': ('UPSCALE_MODEL',),
            'resolution_mode': (['Scale', 'Megapixels', 'Long Edge'],),
            'target_scale': ('FLOAT', {'default': 2.0, 'min': 0.01, 'max': 8.0, 'step': 0.01}),
            'target_megapixels': ('FLOAT', {'default': 4.0, 'min': 0.01, 'max': 256.0, 'step': 0.01}),
            'target_long_edge': ('INT', {'default': 3840, 'min': 1, 'max': 16384}),
        }, "hidden": {"prompt": "PROMPT", "unique_id": "UNIQUE_ID"}}

    RETURN_TYPES = ('INT', 'INT', 'FLOAT', 'FLOAT', 'FLOAT', 'INT', 'INT', 'FLOAT', 'STRING', 'FLOAT', 'INT', 'INT', 'FLOAT', 'INT', 'STRING')
    RETURN_NAMES = ('target_width', 'target_height', 'resize_factor', 'native_scale', 'output_megapixels', 'intermediate_width', 'intermediate_height', 'intermediate_megapixels', 'summary', 'intermediate_buffer_gb', 'source_width', 'source_height', 'source_megapixels', 'batch_size', 'aspect_ratio')
    FUNCTION = 'calculate'
    CATEGORY = 'Wulfgaard Works/Resolution'
    OUTPUT_NODE = True

    def calculate(self, image, upscale_model, resolution_mode,
                  target_scale, target_megapixels, target_long_edge, prompt=None, unique_id=None):
        if len(image.shape) != 4:
            raise ValueError('Wulfgaard: Expected IMAGE shape [batch, height, width, channels].')
        batch, height, width, channels = map(int, image.shape)
        if min(batch, height, width, channels) <= 0:
            raise ValueError('Wulfgaard: Image dimensions must be positive.')
        native = native_scale(upscale_model)
        tw, th, scale = dimensions(width, height, resolution_mode,
                                   target_scale, target_megapixels, target_long_edge)
        iw, ih = round(width * native), round(height * native)
        if min(iw, ih) <= 0:
            raise ValueError('Wulfgaard: Invalid intermediate dimensions.')
        if max(tw, th) > 16384:
            raise ValueError('Wulfgaard: Target exceeds the controller limit of 16384 pixels per edge.')
        factor = resize_factor(scale, native)
        source_mp = megapixels(width, height)
        output_mp = megapixels(tw, th)
        intermediate_mp = megapixels(iw, ih)
        gb = buffer_gb(iw, ih, batch)
        from math import gcd
        divisor = gcd(width, height)
        aspect = f'{width // divisor}:{height // divisor}'
        summary = (
            f'Source: {width}x{height} ({source_mp:.3f} MP), aspect {aspect}, batch {batch}\n'
            f'Model: {native:g}x | Intermediate: {iw}x{ih} ({intermediate_mp:.3f} MP/image)\n'
            f'Target: {tw}x{th} ({output_mp:.3f} MP/image) | Mode: {resolution_mode}\n'
            f'Nominal resize factor: {factor:.8g} | Explicit dimensions recommended\n'
            f'Intermediate RGB float32 tensor estimate: {gb:.3f} GB (whole batch; not peak memory)'
        )
        if gb >= 1.0:
            summary += '\nAdvisory: Intermediate image tensor alone is at least 1 GB.'
        if not 0.01 <= factor <= 8.0:
            summary += '\nAdvisory: Factor outside ImageScaleBy widget range; use explicit dimensions.'
        print(f'[Wulfgaard Works] {summary}')
        result = (tw, th, factor, native, output_mp, iw, ih, intermediate_mp,
                  summary, gb, width, height, source_mp, batch, aspect)

        # No model weights or image pixels are sent through this UI channel.
        advisories = []
        if factor < 1.0:
            advisories.append("Downsample the model output.")
        elif factor > 1.0:
            advisories.append("Additional conventional resizing required.")
        else:
            advisories.append("Target matches the native model scale.")
        if gb >= 1.0:
            advisories.append("Intermediate RGB float32 tensor alone is at least 1 GB.")
        if not 0.01 <= factor <= 8.0:
            advisories.append("Factor outside ImageScaleBy widget range; use explicit dimensions.")

        payload = {
            "schema_version": 1,
            "kind": "controller",
            "loader_context": direct_loader_context(prompt, unique_id, "controller"),
            "settings": {"resolution_mode": resolution_mode, "target_scale": target_scale,
                         "target_megapixels": target_megapixels, "target_long_edge": target_long_edge},
            "source_width": width,
            "source_height": height,
            "source_megapixels": source_mp,
            "aspect_ratio": aspect,
            "batch_size": batch,
            "resolution_mode": resolution_mode,
            "desired_scale": scale,
            "native_scale": native,
            "resize_factor": factor,
            "target_width": tw,
            "target_height": th,
            "output_megapixels": output_mp,
            "intermediate_width": iw,
            "intermediate_height": ih,
            "intermediate_megapixels": intermediate_mp,
            "intermediate_buffer_gb": gb,
            "advisories": advisories,
            "summary": summary,
        }
        return {"result": result, "ui": {"krea_resolution": [payload]}}
