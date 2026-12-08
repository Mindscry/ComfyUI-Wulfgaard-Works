"""Capture direct loader selections from the submitted prompt, not filenames as scale guesses."""

def direct_loader_context(prompt, unique_id, kind):
    if not isinstance(prompt, dict) or unique_id is None:
        return None
    node = prompt.get(str(unique_id), {})
    inputs = node.get('inputs', {})
    expected = [('upscale_model', 'UpscaleModelLoader', 'model_name')]
    if kind == 'controller':
        expected.append(('image', 'LoadImage', 'image'))
    context = {}
    for name, class_type, widget in expected:
        link = inputs.get(name)
        if not isinstance(link, (list, tuple)) or len(link) != 2 or link[1] != 0:
            return None
        upstream = prompt.get(str(link[0]), {})
        value = upstream.get('inputs', {}).get(widget)
        if upstream.get('class_type') != class_type or not isinstance(value, str):
            return None
        context[name] = {'id': str(link[0]), 'value': value}
    return context
