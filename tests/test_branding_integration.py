"""Exercise the real package initializer without requiring ComfyUI or GPU."""
import contextlib
import importlib.util
import io
import os
import re
import tomllib
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = '_wulfgaard_integration_test'


class BrandingIntegrationTests(unittest.TestCase):
    def load_package(self, *, disabled=False, fail_branding=False):
        """Load as an isolated package, similar to ComfyUI's file-based import."""
        spec = importlib.util.spec_from_file_location(
            PACKAGE, ROOT / '__init__.py', submodule_search_locations=[str(ROOT)]
        )
        module = importlib.util.module_from_spec(spec)
        output = io.StringIO()
        env = {'NO_COLOR': '1'}
        if disabled:
            env['WULFGAARD_NO_BANNER'] = '1'
        self.addCleanup(self.clear_modules)
        sys.modules[PACKAGE] = module
        if fail_branding:
            # Simulate an import failure limited to the optional branding package.
            sys.modules[PACKAGE + '.branding'] = None
        with patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(output):
            spec.loader.exec_module(module)
        return module, output.getvalue()

    @staticmethod
    def clear_modules():
        for name in list(sys.modules):
            if name == PACKAGE or name.startswith(PACKAGE + '.'):
                del sys.modules[name]

    def assert_contract(self, module):
        self.assertEqual(set(module.NODE_CLASS_MAPPINGS), {
            'KREAStudioUpscaleCalculator', 'KREAStudioResolutionController', 'WulfgaardResolutionControllerSimple',
            'WulfgaardAssembler', 'WulfgaardAssemblerLite',
        })
        self.assertEqual(set(module.NODE_DISPLAY_NAME_MAPPINGS),
                         set(module.NODE_CLASS_MAPPINGS))
        self.assertEqual(module.WEB_DIRECTORY, './web')
        self.assertEqual(set(module.__all__), {
            'NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS', 'WEB_DIRECTORY'
        })

    def test_live_banner_uses_version_and_registered_count(self):
        module, text = self.load_package()
        self.assert_contract(module)
        with (ROOT / "pyproject.toml").open("rb") as file:
            metadata = tomllib.load(file)

        self.assertEqual(
            module.__version__,
            metadata["project"]["version"],
        )
        self.assertIn(f'Instruments  v{module.__version__}  |  '
                      f'{len(module.NODE_CLASS_MAPPINGS)} nodes', text)
        self.assertEqual(text.count('W U L F G A A R D'), 1)
        self.assertIn('ko-fi.com/wulfgaard', text)
        self.assertIn('github.com/sponsors/Mindscry', text)
        self.assertNotIn('failed', text.lower())
        self.assertNotIn('All reported nodes loaded', text)

    def test_live_label_fits_compact_terminal(self):
        module, _ = self.load_package()
        from branding.banner import render_banner
        for cols in (34, 40, 55, 70, 80, 100, 110):
            with self.subTest(columns=cols):
                text = render_banner('Instruments', module.__version__,
                                     len(module.NODE_CLASS_MAPPINGS), columns=cols)
                plain = re.sub(r'\x1b\[[0-9;]*m', '', text)
                self.assertLessEqual(max(map(len, plain.splitlines())), cols)

    def test_disabled_banner_keeps_registration(self):
        module, text = self.load_package(disabled=True)
        self.assert_contract(module)
        self.assertEqual(text, '')

    def test_missing_branding_keeps_registration(self):
        module, text = self.load_package(fail_branding=True)
        self.assert_contract(module)
        self.assertEqual(text, '')


if __name__ == '__main__':
    unittest.main()
