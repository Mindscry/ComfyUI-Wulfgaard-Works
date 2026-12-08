"""Pure Python helpers; no ComfyUI or tensor dependencies."""
import math


def native_scale(model):
    try:
        scale = float(model.scale)
    except (AttributeError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError('Wulfgaard: Model has no readable native scale.') from exc
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError('Wulfgaard: Native model scale must be finite and positive.')
    return scale


def resize_factor(desired, native):
    return desired / native


def megapixels(width, height):
    return width * height / 1_000_000


def buffer_gb(width, height, batch, channels=3):
    return width * height * channels * 4 * batch / 1_000_000_000


def dimensions(width, height, mode, scale, mp, edge):
    if mode == 'Megapixels':
        scale = math.sqrt(mp * 1_000_000 / (width * height))
    elif mode == 'Long Edge':
        scale = edge / max(width, height)
    elif mode != 'Scale':
        raise ValueError(f'Wulfgaard: Unknown resolution mode: {mode}')
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError('Wulfgaard: Target scale must be finite and positive.')
    tw, th = max(1, round(width * scale)), max(1, round(height * scale))
    if mode == 'Long Edge':
        if width >= height:
            tw = int(edge)
        else:
            th = int(edge)
    return tw, th, scale
