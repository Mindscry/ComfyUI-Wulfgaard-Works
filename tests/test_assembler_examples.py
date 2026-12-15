"""Exercise the shipped example assets through the actual Python adapter.

The saved workflow widget order is checked, not loaded by a real frontend.
The live host checks in docs/ASSEMBLER-ACCEPTANCE.md remain mandatory.
"""
import importlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = '_ww_assembler_examples_test'
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package
adapter = importlib.import_module(f'{PACKAGE}.nodes.assembler')
core = importlib.import_module(f'{PACKAGE}.assembler')


class ExampleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.user = Path(temp.name)
        self.library = self.user.joinpath(*adapter.LIBRARY_COMPONENTS, 'ASSEMBLER DEMO')
        shutil.copytree(ROOT / 'example_libraries' / 'ASSEMBLER DEMO', self.library)
        host = types.ModuleType('folder_paths')
        host.get_user_directory = lambda: str(self.user)
        patcher = patch.dict(sys.modules, {'folder_paths': host})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.node = adapter.WulfgaardAssembler()

    def example(self, slug):
        graph = json.loads((ROOT / 'example_workflows' / f'assembler-{slug}.json').read_text(encoding='utf-8'))
        self.assertEqual(graph['version'], 0.4)
        self.assertEqual(graph['links'], [])
        self.assertEqual([node['type'] for node in graph['nodes']], ['WulfgaardAssembler', 'Note'])
        node = graph['nodes'][0]
        self.assertEqual([port['name'] for port in node['outputs']], list(self.node.RETURN_NAMES))
        template, seed, control, library, manual = node['widgets_values']
        self.assertEqual(control, 'fixed')
        return template, seed, library, manual

    def check_result(self, out, expected):
        prompt, breakdown, raw = out['result']
        manifest = json.loads(raw)
        self.assertEqual(prompt, expected)
        self.assertEqual(manifest['text'], prompt)
        self.assertEqual(manifest['schema_version'], 2)
        payload = out['ui']['wulfgaard_assembler'][0]
        self.assertEqual(payload['prompt'], prompt)
        self.assertEqual(payload['breakdown'], breakdown)
        return manifest

    def test_inline_example(self):
        args = self.example('inline')
        result = self.node.compose(*args)
        self.check_result(result, 'A blue dragon guarding a castle.')
        self.assertEqual(result, self.node.compose(*args))
        template, _, library, manual = args
        self.check_result(self.node.compose(template, 0, library, manual),
                          'A blue dragon guarding a cave.')

    def test_named_example(self):
        result = self.node.compose(*self.example('library'))
        manifest = self.check_result(result, 'A young woman with silver hair, wearing a white suit, under snow.')
        self.assertEqual(manifest['library'], 'ASSEMBLER DEMO')
        self.assertEqual(manifest['manual_selections'], {'2': 2, '3': 2, '3/w2/1': 2})
        self.assertEqual([s['address'] for s in manifest['selections'] if s['mode'] == 'manual'], ['2', '3', '3/w2/1'])

    def test_named_example_edit_same_seed(self):
        args = self.example('library')
        original = json.loads(self.node.compose(*args)['result'][2])
        (self.library / 'appearance' / 'hair' / 'color.txt').write_text('# Hair colors\nblack\ncopper\nred\n', encoding='utf-8')
        edited = self.check_result(self.node.compose(*args), 'A young woman with copper hair, wearing a white suit, under snow.')
        self.assertNotEqual(original['library_revision'], edited['library_revision'])
        self.assertEqual(original['composition_seed'], edited['composition_seed'])

    def test_legacy_without_optional_widget(self):
        result = self.node.compose('A {3::red|1::blue} dragon guarding a {castle|cave}.', 42, '')
        self.check_result(result, 'A red dragon guarding a castle.')
        self.assertEqual(result, self.node.compose('A {3::red|1::blue} dragon guarding a {castle|cave}.', 42, '', ''))

    def test_literal_escapes_and_weighted_syntax(self):
        result = self.node.compose(r'Literal \{red|blue\}; \__color\__. {3::red|1::blue}', 42, '')
        self.check_result(result, 'Literal {red|blue}; __color__. red')

    def test_nested_override_and_unreached_error(self):
        template = '{red|{blue|green}} {sun|rain}'
        self.check_result(self.node.compose(template, 42, '', '{"1":2,"1/a2/1":2}'), 'green sun')
        with self.assertRaisesRegex(core.ResolutionError, 'UNREACHED_OVERRIDE'):
            self.node.compose(template, 42, '', '{"1":1,"1/a2/1":2}')


if __name__ == '__main__':
    unittest.main()
