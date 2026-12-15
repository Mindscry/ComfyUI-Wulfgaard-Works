"""Lite is a second adapter, not a second composition implementation."""
import importlib
import math
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "_ww_assembler_lite_test"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package
lite = importlib.import_module(f"{PACKAGE}.nodes.assembler_lite")
adapter = importlib.import_module(f"{PACKAGE}.nodes.assembler")
core = importlib.import_module(f"{PACKAGE}.assembler")


class LiteTests(unittest.TestCase):
    def setUp(self):
        self.node = lite.WulfgaardAssemblerLite()

    def test_contract(self):
        fields = self.node.INPUT_TYPES()
        required = fields["required"]
        self.assertEqual(tuple(required), ("enable_wildcard_mode", "template", "composition_seed", "library"))
        self.assertFalse(required["enable_wildcard_mode"][1]["default"])
        self.assertEqual(required["template"][1]["default"], "")
        self.assertTrue(required["template"][1]["multiline"])
        self.assertFalse(required["template"][1]["dynamicPrompts"])
        self.assertTrue(required["composition_seed"][1]["control_after_generate"])
        self.assertEqual(self.node.RETURN_TYPES, ("STRING",))
        self.assertEqual(self.node.RETURN_NAMES, ("prompt",))
        self.assertTrue(self.node.OUTPUT_NODE)

    def test_full_contract_not_mutated(self):
        before = adapter.WulfgaardAssembler.INPUT_TYPES()
        self.node.INPUT_TYPES()["required"]["template"][1]["default"] = "changed"
        self.assertEqual(adapter.WulfgaardAssembler.INPUT_TYPES(), before)
        self.assertNotIn("enable_wildcard_mode", before["required"])
        self.assertEqual(adapter.WulfgaardAssembler.RETURN_NAMES, ("prompt", "breakdown", "manifest"))

    def test_direct_verbatim(self):
        for text in ("", "  \n雪 — café\t ", "{red|blue}", "{broken", "__missing__", r"\{red|blue\}", "<script>test</script>"):
            with self.subTest(text=text):
                self.assertEqual(self.node.compose(False, text)["result"], (text,))

    def test_direct_bypasses_every_composition_operation(self):
        with patch.object(adapter.WulfgaardAssembler, "compose", side_effect=AssertionError("composition called")), \
             patch.object(adapter, "load_library", side_effect=AssertionError("disk called")), \
             patch.object(adapter, "resolve", side_effect=AssertionError("engine called")):
            out = self.node.compose(False, "{unclosed", -1, "../../nope", "not JSON")
        self.assertEqual(out["result"], ("{unclosed",))
        self.assertEqual(out["ui"], {"wulfgaard_assembler_lite": [{"schema_version": 1, "mode": "direct"}]})

    def test_enabled_delegates_exactly(self):
        for seed in (0, 1, 42, 8192, 2**53-1):
            for manual in ("", '{"1":2,"1/a2/1":2}'):
                args = ("{red|{blue|green}} {sun|rain}", seed, "", manual)
                full = adapter.WulfgaardAssembler().compose(*args)
                result = self.node.compose(True, *args)
                self.assertEqual(result["result"], full["result"][:1])
                self.assertEqual(result["ui"]["wulfgaard_assembler_lite"][0],
                                 dict(full["ui"]["wulfgaard_assembler"][0], mode="compose"))

    def test_enabled_library_and_edit(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).joinpath(*adapter.LIBRARY_COMPONENTS, "DEMO")
            root.mkdir(parents=True)
            colors = root / "color.txt"
            colors.write_text("black\nsilver\nred\n", encoding="utf-8")
            host = types.ModuleType("folder_paths")
            host.get_user_directory = lambda: temp
            with patch.dict(sys.modules, {"folder_paths": host}):
                args = ("__color__", 42, "DEMO", '{"1":2}')
                self.assertEqual(self.node.compose(True, *args)["result"], ("silver",))
                colors.write_text("black\ncopper\nred\n", encoding="utf-8")
                self.assertEqual(self.node.compose(True, *args)["result"], ("copper",))
                self.assertEqual(self.node.compose(False, *args)["result"], ("__color__",))

    def test_enabled_errors_are_not_swallowed(self):
        with self.assertRaisesRegex(core.ResolutionError, "UNCLOSED_CHOICE"):
            self.node.compose(True, "{bad", 42, "")
        with self.assertRaisesRegex(core.ResolutionError, "UNREACHED_OVERRIDE"):
            self.node.compose(True, "{red|{blue|green}}", 42, "", '{"1":1,"1/a2/1":2}')
        with self.assertRaisesRegex(core.LibraryError, "INVALID_LIBRARY"):
            self.node.compose(True, "hello", 42, "../bad")

    def test_toggle_round_trip(self):
        args = ("{red|blue} {sun|rain}", 42, "", '{"1":2}')
        first = self.node.compose(True, *args)
        self.assertEqual(self.node.compose(False, *args)["result"], (args[0],))
        self.assertEqual(self.node.compose(True, *args), first)

    def test_cache_policy(self):
        self.assertEqual(self.node.IS_CHANGED(False, "not a library"), "assembler-lite-direct-v1")
        self.assertEqual(self.node.IS_CHANGED(True, ""), adapter.WulfgaardAssembler.IS_CHANGED(library=""))
        self.assertTrue(math.isnan(self.node.IS_CHANGED(True, "DEMO")))
        self.assertTrue(math.isnan(self.node.IS_CHANGED(True, None)))
        self.assertTrue(math.isnan(self.node.IS_CHANGED(None, "")))

    def test_lazy_link_policy(self):
        fields = self.node.INPUT_TYPES()
        self.assertTrue(fields["required"]["composition_seed"][1]["lazy"])
        self.assertTrue(fields["required"]["library"][1]["lazy"])
        self.assertTrue(fields["optional"]["manual_selections"][1]["lazy"])
        self.assertEqual(self.node.check_lazy_status(False, "hello"), [])
        self.assertEqual(self.node.check_lazy_status(True, "hello"), ["composition_seed", "library"])
        self.assertEqual(self.node.check_lazy_status(True, "hello", 42, "", None), ["manual_selections"])
        self.assertEqual(self.node.check_lazy_status(True, "hello", 42, "", ""), [])
        self.assertEqual(self.node.check_lazy_status(True, "hello", 42, None, ""), ["library"])

    def test_preview_truncation_does_not_truncate_output(self):
        text = "x" * (adapter.PREVIEW_CHAR_LIMIT + 1)
        result = self.node.compose(True, text)
        self.assertEqual(result["result"], (text,))
        self.assertIn("Preview truncated", result["ui"]["wulfgaard_assembler_lite"][0]["prompt"])


if __name__ == "__main__":
    unittest.main()
