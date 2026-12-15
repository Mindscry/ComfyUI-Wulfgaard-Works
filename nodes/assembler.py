"""ComfyUI adapter for the standalone ASSEMBLER engine (Phase I-D).

No parsing or random selection occurs in JavaScript. All graph outputs and
preview data originate from the same Python ResolutionResult.
"""
from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
import stat

from ..assembler import LibraryError, load_library, resolve, parse_manual_selections

# Browser number widgets cannot represent all uint64 values exactly. Keep
# the core's uint64 contract, but use the exact JavaScript integer range here.
MAX_WIDGET_SEED = (1 << 53) - 1
LIBRARY_COMPONENTS = ("__wulfgaard_works", "assembler", "libraries")
MANIFEST_SCHEMA_VERSION = 2
PREVIEW_CHAR_LIMIT = 20_000


def _library_name(name: str) -> str:
    # A graph chooses a single collection name, never a filesystem path.
    if not isinstance(name, str):
        raise LibraryError("INVALID_LIBRARY", "Library must be a collection name")
    if name == "":
        return name  # Explicit inline-only mode: no filesystem access.
    if (len(name) > 128 or name != name.strip() or name.endswith(".")
            or not all(c.isalnum() or c in " _.-+" for c in name)
            or name in (".", "..")):
        raise LibraryError("INVALID_LIBRARY", "Use one collection folder name, not a path")
    return name


def _collection_directory(name: str) -> Path:
    # Import the host API only when a named library is actually requested.
    # The configured ComfyUI user directory is the trusted administrator root.
    import folder_paths

    name = _library_name(name)
    if not name:
        raise LibraryError("INVALID_LIBRARY", "An empty library name has no directory")
    relative = "/".join((*LIBRARY_COMPONENTS, name))
    try:
        root = Path(folder_paths.get_user_directory()).resolve(strict=True)
        candidate = root
        for component in (*LIBRARY_COMPONENTS, name):
            candidate = candidate / component
            info = candidate.lstat()
            if (stat.S_ISLNK(info.st_mode)
                    or getattr(info, "st_file_attributes", 0)
                    & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
                raise LibraryError("LINK_NOT_ALLOWED", "Collection path contains a link or reparse point", path=relative)
            if not stat.S_ISDIR(info.st_mode):
                raise LibraryError("INVALID_LIBRARY", "Collection path must be a directory", path=relative)
        if not candidate.resolve(strict=True).is_relative_to(root):
            raise LibraryError("OUTSIDE_ROOT", "Collection resolves outside the configured user directory", path=relative)
        return candidate
    except FileNotFoundError as exc:
        raise LibraryError("LIBRARY_NOT_FOUND", "Create the collection folder in the configured ComfyUI user directory", path=relative) from exc
    except (OSError, RuntimeError) as exc:
        raise LibraryError("LIBRARY_ACCESS_FAILED", "Cannot access the collection directory", path=relative) from exc


def _manifest(template, name, result):
    # Explicit schema, independent of the dataclass's future representation.
    # Encode potentially large exact integers as decimal strings, not JS
    # Numbers. Small bounded indices/counts remain JSON numbers.
    selections = []
    for selection in result.selections:
        record = asdict(selection)
        for key in ("ticket", "selected_weight", "total_weight"):
            record[key] = str(record[key]) if record[key] is not None else None
        selections.append(record)
    return json.dumps({
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "engine_version": result.engine_version,
        "composition_seed": str(result.composition_seed),
        "library": name or None,
        "library_revision": result.library_revision,
        "template": template,
        "text": result.text,
        "limits": asdict(result.limits),
        "evaluations": result.evaluations,
        "selections": selections,
        "manual_selections": dict(result.manual_selections),
    }, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _breakdown(name, result):
    lines = [
        f"ASSEMBLER | Engine {result.engine_version}",
        f"Composition seed: {result.composition_seed}",
        f"Library: {name or '(inline only)'}",
        f"Library revision: {result.library_revision or '(none)'}",
        f"Selections: {len(result.selections)} | Manual: {len(result.manual_selections)} | Evaluated nodes: {result.evaluations}",
        'To select manually, enter JSON such as {"1": 2} using the addresses below.',
    ]
    for number, selected in enumerate(result.selections, 1):
        loc = selected.location
        location = f"{loc.path or '<template>'}:{loc.line}:{loc.column}"
        detail = (f"{number}. [{selected.address}] {selected.mode.upper()} {selected.kind} [{location}] | "
                  f"option {selected.selected_index + 1}/{selected.option_count} | "
                  f"base weight {selected.selected_weight}/{selected.total_weight} | "
                  f"ticket {selected.ticket if selected.ticket is not None else '(manual)'}")
        if selected.kind == "wildcard":
            detail += f" | {selected.wildcard_name} -> {selected.entry_path}:{selected.entry_line}"
        lines.append(detail)
    return "\n".join(lines)


def _preview(text):
    # Bound browser payloads separately from full STRING graph outputs.
    if len(text) <= PREVIEW_CHAR_LIMIT:
        return text
    return text[:PREVIEW_CHAR_LIMIT] + "\n[Preview truncated; graph output is complete.]"


class WulfgaardAssembler:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {
            "template": ("STRING", {"multiline": True, "dynamicPrompts": False,
                                     "default": "A {red|blue|silver} dragon guarding a {castle|cave}.",
                                     "tooltip": "ASSEMBLER template. Native ComfyUI dynamic prompts are disabled here."}),
            "composition_seed": ("INT", {"default": 0, "min": 0, "max": MAX_WIDGET_SEED,
                                         "step": 1, "control_after_generate": True,
                                         "tooltip": "Independent composition seed. Set control after generate to fixed for repeatability."}),
            "library": ("STRING", {"default": "", "multiline": False, "dynamicPrompts": False,
                                    "tooltip": "Exact collection folder name. Blank means inline-only; no absolute or relative paths."}),
        }, "optional": {
            "manual_selections": ("STRING", {"default": "", "multiline": True, "dynamicPrompts": False,
                "tooltip": 'Optional JSON object: {"1": 2} selects option 2 at address 1. See the breakdown. Blank means random.'}),
        }}

    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("prompt", "breakdown", "manifest")
    FUNCTION = "compose"
    CATEGORY = "Wulfgaard Works/Composition"
    OUTPUT_NODE = True  # Preview independently of any image generation nodes.
    DESCRIPTION = "Compose deterministic wildcard prompts, with a separate seed and a readable execution trace."

    @classmethod
    def IS_CHANGED(cls, library=None, **kwargs):
        # ComfyUI supplies constants, not upstream values, to this hook.
        # Named/linked/unknown libraries are conservatively re-read on each
        # queue so in-place edits cannot be hidden by a stale graph cache.
        # Avoid a fingerprint/load race and a second disk scan per execution.
        # Inline-only templates can use the normal graph input cache.
        return "assembler-inline-v2" if library == "" else float("nan")

    def compose(self, template, composition_seed, library, manual_selections=""):
        if type(composition_seed) is not int or not 0 <= composition_seed <= MAX_WIDGET_SEED:
            raise ValueError(f"Composition seed must be an integer from 0 to {MAX_WIDGET_SEED}")
        overrides = parse_manual_selections(manual_selections)
        name = _library_name(library)
        snapshot = load_library(_collection_directory(name)) if name else None
        result = resolve(template, snapshot, seed=composition_seed, manual_selections=overrides)
        breakdown = _breakdown(name, result)
        manifest = _manifest(template, name, result)
        payload = {
            "schema_version": 1,
            "composition_seed": str(result.composition_seed),
            "library": name,
            "selection_count": len(result.selections),
            "prompt": _preview(result.text),
            "breakdown": _preview(breakdown),
        }
        return {"result": (result.text, breakdown, manifest),
                "ui": {"wulfgaard_assembler": [payload]}}
