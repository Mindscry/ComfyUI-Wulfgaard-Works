"""Phase I-D adapter regression without a ComfyUI server or GPU.

Use a synthetic package namespace to exercise real relative imports, without
executing the unrelated Resolution Instruments during focused adapter tests.
Registration is tested separately using stand-ins for those existing nodes.
"""
import importlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import tempfile
import tomllib
import types
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "_ww_assembler_adapter_test"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package
adapter = importlib.import_module(f"{PACKAGE}.nodes.assembler")
core = importlib.import_module(f"{PACKAGE}.assembler")
Node = adapter.WulfgaardAssembler


class NodeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.user = Path(self.temp.name) / "user"
        self.user.mkdir()
        self.host = types.ModuleType("folder_paths")
        self.host.get_user_directory = lambda: str(self.user)
        patcher = patch.dict(sys.modules, {"folder_paths": self.host})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.root = self.user.joinpath(*adapter.LIBRARY_COMPONENTS)
        self.library = self.root / "BLACK FOX"
        self.library.mkdir(parents=True)
        (self.library / "color.txt").write_text("black\nsilver\nred\n", encoding="utf-8")
        self.node = Node()

    def compose(self, text="__color__", seed=42, name="BLACK FOX"):
        return self.node.compose(text, seed, name)

    def test_node_contract(self):
        required = Node.INPUT_TYPES()["required"]
        self.assertEqual(tuple(required), ("template", "composition_seed", "library"))
        self.assertEqual(required["template"][0], "STRING")
        self.assertTrue(required["template"][1]["multiline"])
        self.assertFalse(required["template"][1]["dynamicPrompts"])
        self.assertFalse(required["library"][1]["dynamicPrompts"])
        self.assertTrue(required["composition_seed"][1]["control_after_generate"])
        self.assertEqual(required["composition_seed"][1]["max"], 2**53-1)
        self.assertEqual(Node.RETURN_TYPES, ("STRING",)*3)
        self.assertEqual(Node.RETURN_NAMES, ("prompt", "breakdown", "manifest"))
        self.assertTrue(Node.OUTPUT_NODE)
        self.assertEqual(Node.FUNCTION, "compose")

    def test_optional_manual_widget(self):
        optional = Node.INPUT_TYPES()["optional"]["manual_selections"]
        self.assertEqual(optional[0], "STRING")
        self.assertEqual(optional[1]["default"], "")
        self.assertFalse(optional[1]["dynamicPrompts"])

    def test_manual_manifest_and_breakdown(self):
        out = self.node.compose("{a|b} __color__", 42, "BLACK FOX", '{"1":2,"2":1}')
        prompt, breakdown, manifest = out["result"]
        data = json.loads(manifest)
        self.assertEqual(prompt, "b black")
        self.assertEqual(data["schema_version"], 2)
        self.assertEqual(data["manual_selections"], {"1":2,"2":1})
        self.assertEqual(data["selections"][0]["mode"], "manual")
        self.assertEqual(data["selections"][0]["address"], "1")
        self.assertIsNone(data["selections"][0]["ticket"])
        self.assertIn("[1] MANUAL choice", breakdown)
        self.assertIn("ticket (manual)", breakdown)
        self.assertEqual(out["ui"]["wulfgaard_assembler"][0]["breakdown"], breakdown)

    def test_blank_manual_field_preserves_old_call(self):
        self.assertEqual(self.node.compose("{a|b}", 42, ""),
                         self.node.compose("{a|b}", 42, "", ""))

    def test_bad_override_propagates(self):
        with self.assertRaisesRegex(core.OverrideError, "DUPLICATE_OVERRIDE"):
            self.node.compose("{a|b}", 42, "", '{"1":1,"1":2}')
        with self.assertRaisesRegex(core.ResolutionError, "UNREACHED_OVERRIDE"):
            self.node.compose("{a|b}", 42, "", '{"2":1}')

    def test_inline_needs_no_filesystem(self):
        with patch.object(self.host, "get_user_directory", side_effect=AssertionError("accessed disk")):
            out = self.compose("A {red|blue} dragon.", name="")
        self.assertEqual(out["result"][0], core.resolve("A {red|blue} dragon.", seed=42).text)
        data = json.loads(out["result"][2])
        self.assertIsNone(data["library"])
        self.assertIsNone(data["library_revision"])

    def test_golden_library_matches_core(self):
        template = "A {3::young|1::old} woman with __color__ hair."
        expected = core.resolve(template, core.load_library(self.library), seed=42)
        out = self.compose(template)
        self.assertEqual(out["result"][0], expected.text)
        self.assertEqual(json.loads(out["result"][2])["library_revision"], expected.library_revision)

    def test_fixed_seed_is_repeatable(self):
        self.assertEqual(self.compose(), self.compose())

    def test_seed_range(self):
        for seed in (-1, 2**53, True, 2.0, "42"):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                self.compose(seed=seed)
        out = self.compose(seed=2**53-1)
        self.assertEqual(json.loads(out["result"][2])["composition_seed"], str(2**53-1))

    def test_manifest_schema_and_exact_numbers(self):
        text = "{123456789012345678901234567890::a|1::b} __color__"
        out = self.compose(text)
        manifest = json.loads(out["result"][2])
        self.assertEqual(manifest["schema_version"], 2)
        self.assertEqual(manifest["engine_version"], core.ENGINE_VERSION)
        self.assertEqual(manifest["template"], text)
        self.assertEqual(manifest["text"], out["result"][0])
        self.assertEqual(manifest["composition_seed"], "42")
        self.assertEqual(manifest["selections"][0]["total_weight"], "123456789012345678901234567891")
        for record in manifest["selections"]:
            for key in ("ticket", "selected_weight", "total_weight"):
                self.assertIsInstance(record[key], str)
        self.assertEqual(manifest["selections"][1]["entry_path"], "color.txt")
        self.assertNotIn(str(self.user), out["result"][2])

    def test_ui_matches_graph(self):
        out = self.compose()
        payload = out["ui"]["wulfgaard_assembler"][0]
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["prompt"], out["result"][0])
        self.assertEqual(payload["breakdown"], out["result"][1])
        self.assertEqual(payload["selection_count"], 1)
        self.assertIn("color.txt:", payload["breakdown"])
        self.assertIn("Composition seed: 42", payload["breakdown"])

    def test_preview_bound_does_not_truncate_graph(self):
        text = "é" * (adapter.PREVIEW_CHAR_LIMIT + 1)
        out = self.compose(text, name="")
        self.assertEqual(out["result"][0], text)
        self.assertEqual(json.loads(out["result"][2])["text"], text)
        self.assertIn("Preview truncated", out["ui"]["wulfgaard_assembler"][0]["prompt"])

    def test_breakdown_preview_bound(self):
        out = self.compose("{a|b}" * 500, name="")
        self.assertGreater(len(out["result"][1]), adapter.PREVIEW_CHAR_LIMIT)
        self.assertIn("Preview truncated", out["ui"]["wulfgaard_assembler"][0]["breakdown"])
        self.assertEqual(len(json.loads(out["result"][2])["selections"]), 500)

    def test_cache_policy(self):
        self.assertEqual(Node.IS_CHANGED(library=""), Node.IS_CHANGED(library=""))
        for name in (None, "BLACK FOX", ["upstream", 0]):
            with self.subTest(name=name):
                self.assertTrue(math.isnan(Node.IS_CHANGED(library=name)))
        self.assertTrue(math.isnan(Node.IS_CHANGED()))

    def test_cache_hook_does_not_touch_files(self):
        with patch.object(self.host, "get_user_directory", side_effect=AssertionError("accessed disk")):
            self.assertTrue(math.isnan(Node.IS_CHANGED(library="BLACK FOX")))

    def test_changed_library_is_observed(self):
        before = self.compose()
        (self.library / "color.txt").write_text("violet\n", encoding="utf-8")
        after = self.compose()
        self.assertEqual(after["result"][0], "violet")
        self.assertNotEqual(json.loads(before["result"][2])["library_revision"], json.loads(after["result"][2])["library_revision"])

    def test_empty_library_allows_inline(self):
        (self.root / "Empty").mkdir()
        data = json.loads(self.compose("plain", name="Empty")["result"][2])
        self.assertIsNotNone(data["library_revision"])

    def test_distinct_collections(self):
        (self.root / "COMMODITY").mkdir()
        (self.root / "COMMODITY" / "color.txt").write_text("gold\n", encoding="utf-8")
        self.assertEqual(self.compose(name="COMMODITY")["result"][0], "gold")
        self.assertIn(self.compose()["result"][0], ("red", "black", "silver"))

    def test_bad_library_name_rejected(self):
        for name in ("..", ".", "../BLACK FOX", "a/b", "a\\b", "C:\\secret", "/tmp", "BLACK FOX ", "name.", " a", "a\x00b", "*", "a"*129, None):
            with self.subTest(name=name), self.assertRaisesRegex(core.LibraryError, "INVALID_LIBRARY"):
                self.compose(name=name)

    def test_missing_collection_fails_without_creation(self):
        with self.assertRaisesRegex(core.LibraryError, "LIBRARY_NOT_FOUND"):
            self.compose(name="Not Found")
        self.assertFalse((self.root / "Not Found").exists())

    def test_collection_must_be_directory(self):
        (self.root / "NotDirectory").write_text("test", encoding="utf-8")
        with self.assertRaisesRegex(core.LibraryError, "INVALID_LIBRARY"):
            self.compose(name="NotDirectory")

    def test_collection_symlink_rejected(self):
        try:
            (self.root / "Alias").symlink_to(self.library, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(str(exc))
        with self.assertRaisesRegex(core.LibraryError, "LINK_NOT_ALLOWED"):
            self.compose(name="Alias")

    def test_ancestor_symlink_rejected(self):
        moved = self.user / "moved"
        self.root.rename(moved)
        try:
            self.root.symlink_to(moved, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(str(exc))
        with self.assertRaisesRegex(core.LibraryError, "LINK_NOT_ALLOWED"):
            self.compose()

    def test_invalid_template_propagates(self):
        with self.assertRaisesRegex(core.ResolutionError, "UNCLOSED_CHOICE"):
            self.compose("{red|blue", name="")

    def test_missing_reference_propagates(self):
        with self.assertRaisesRegex(core.ResolutionError, "MISSING_WILDCARD"):
            self.compose("__missing__")

    def test_invalid_encoding_propagates(self):
        (self.library / "color.txt").write_bytes(b"\xff")
        with self.assertRaisesRegex(core.LibraryError, "INVALID_ENCODING"):
            self.compose()

    def test_unicode_literal_preserved(self):
        out = self.compose("雪 — café <script>alert(1)</script>", name="")
        self.assertIn("雪 — café", out["result"][2])
        self.assertEqual(json.loads(out["result"][2])["text"], out["result"][0])

    def test_package_registration_keeps_existing_identifiers(self):
        registration_name = "_ww_assembler_registration_test"
        fake_modules = {}
        for filename, cls_name in (("upscale_calculator", "KREAUpscaleCalculator"),
                                   ("resolution_controller", "KREAResolutionController"),
                                   ("resolution_controller_simple", "WulfgaardResolutionControllerSimple")):
            module_name = f"{registration_name}.nodes.{filename}"
            module = types.ModuleType(module_name)
            setattr(module, cls_name, type(cls_name, (), {}))
            fake_modules[module_name] = module
        branding = types.ModuleType(f"{registration_name}.branding")
        calls = []
        branding.print_banner = lambda **kwargs: calls.append(kwargs)
        fake_modules[branding.__name__] = branding
        spec = importlib.util.spec_from_file_location(registration_name, ROOT / "__init__.py", submodule_search_locations=[str(ROOT)])
        pkg = importlib.util.module_from_spec(spec)
        fake_modules[registration_name] = pkg
        with patch.dict(sys.modules, fake_modules):
            spec.loader.exec_module(pkg)
            self.assertEqual(set(pkg.NODE_CLASS_MAPPINGS), {"KREAStudioUpscaleCalculator", "KREAStudioResolutionController", "WulfgaardResolutionControllerSimple", "WulfgaardAssembler", "WulfgaardAssemblerLite"})
            self.assertEqual(set(pkg.NODE_DISPLAY_NAME_MAPPINGS), set(pkg.NODE_CLASS_MAPPINGS))
            self.assertEqual(pkg.NODE_CLASS_MAPPINGS["WulfgaardAssembler"].RETURN_NAMES, Node.RETURN_NAMES)
            with (ROOT / "pyproject.toml").open("rb") as file:
                metadata = tomllib.load(file)
            self.assertEqual(pkg.__version__, metadata["project"]["version"])
            self.assertEqual(pkg.WEB_DIRECTORY, "./web")
            self.assertEqual(calls[0]["node_count"], 5)
            self.assertEqual(pkg.NODE_CLASS_MAPPINGS["WulfgaardAssemblerLite"].RETURN_NAMES, ("prompt",))


if __name__ == "__main__":
    unittest.main()
