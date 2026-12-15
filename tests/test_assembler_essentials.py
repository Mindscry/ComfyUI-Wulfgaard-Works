"""Distribution-owned starter content, independent receipts and Lite example."""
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
PACKAGE = '_ww_essentials_test'
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package
core = importlib.import_module(f'{PACKAGE}.assembler')
bootstrap = importlib.import_module(f'{PACKAGE}.storage.bootstrap')
adapter = importlib.import_module(f'{PACKAGE}.nodes.assembler')
lite = importlib.import_module(f'{PACKAGE}.nodes.assembler_lite')
SOURCE = ROOT / 'example_libraries' / 'ASSEMBLER ESSENTIALS'
GOLDEN = ('A futuristic research settlement inspired by a weathered stone archway. '
          'A distant alien horizon, a crisp beam fading into haze, a spacious composition '
          'with negative space, retro-futurist design.')


def references(sequence):
    for node in sequence.children:
        if isinstance(node, core.WildcardReference):
            yield node.name.casefold()
        elif isinstance(node, core.Choice):
            for alternative in node.alternatives:
                yield from references(alternative.body)


class EssentialsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library = core.load_library(SOURCE)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.user = Path(temp.name) / 'user'
        self.root = self.user / '__wulfgaard_works'
        self.libraries = self.root / 'assembler' / 'libraries'
        self.essentials = self.libraries / SOURCE.name
        self.demo = self.libraries / 'ASSEMBLER DEMO'
        self.receipts = self.root / 'initialization'
        self.host = types.ModuleType('folder_paths')
        self.host.get_user_directory = lambda: str(self.user)
        self.host.get_system_user_directory = lambda name: str(self.user / ('__' + name))

    def initialize(self):
        return bootstrap.initialize_storage(self.host)

    def test_distribution_inventory(self):
        self.assertEqual(len(self.library.files), 36)
        self.assertEqual(self.library.entry_count, 1020)
        for name, file in self.library.files.items():
            self.assertEqual(len(file.entries), 10 if name.startswith('templates/') else 30)
            texts = [e.text for e in file.entries]
            self.assertEqual(len(texts), len(set(texts)), name)
        starter_id, name, paths = bootstrap.STARTERS[1]
        self.assertEqual((starter_id, name), ('assembler-essentials', SOURCE.name))
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(set(paths), {p.relative_to(SOURCE).as_posix() for p in SOURCE.rglob('*.txt')})

    def test_every_entry_parses_and_all_branches_have_known_acyclic_dependencies(self):
        graph = {}
        for name, file in self.library.files.items():
            graph[name] = set()
            for entry in file.entries:
                with self.subTest(file=name, line=entry.line_number):
                    tree = core.parse_template(entry.text)
                    graph[name].update(references(tree))
            self.assertTrue(graph[name] <= set(self.library.files), name)
        visited = set()
        def visit(name, active):
            self.assertNotIn(name, active, f'cycle at {name}')
            if name not in visited:
                for child in graph[name]:
                    visit(child, active | {name})
                visited.add(name)
        for name in graph:
            visit(name, set())

    def test_all_complete_templates_reachable_and_resolvable(self):
        # Force each root entry, then sample each of its downstream choices.
        for name in ('portrait', 'landscape', 'science-fiction'):
            for option in range(1, 11):
                for seed in range(16):
                    r = core.resolve(f'__templates/{name}__', self.library, seed=seed,
                                     manual_selections={'1': option})
                    self.assertTrue(r.text.strip())
                    self.assertNotIn('__', r.text)
                    self.assertNotIn('{', r.text)
                    self.assertEqual(r.selections[0].selected_index, option - 1)

    def test_all_standalone_files_resolve(self):
        for name in self.library.files:
            for seed in (0, 1, 42, 8192):
                template = f'__{name}__'
                result = core.resolve(template, self.library, seed=seed)
                self.assertTrue(result.text)
                self.assertEqual(result, core.resolve(template, self.library, seed=seed))

    def test_fresh_install_both_collections_exact_bytes(self):
        self.assertEqual(self.initialize(), {'assembler-demo': 'installed', 'assembler-essentials': 'installed'})
        actual = {p.relative_to(self.essentials).as_posix(): p.read_bytes() for p in self.essentials.rglob('*.txt')}
        expected = {p.relative_to(SOURCE).as_posix(): p.read_bytes() for p in SOURCE.rglob('*.txt')}
        self.assertEqual(actual, expected)
        self.assertEqual(core.load_library(self.essentials).revision, self.library.revision)
        for starter in ('assembler-demo', 'assembler-essentials'):
            receipt = json.loads((self.receipts / f'{starter}.json').read_text())
            self.assertEqual(receipt['state'], 'installation_attempted')

    def test_existing_demo_receipt_does_not_block_new_starter(self):
        with patch.object(bootstrap, 'STARTERS', bootstrap.STARTERS[:1]):
            self.initialize()
        shutil.rmtree(self.demo)
        receipt = self.receipts / 'assembler-demo.json'
        before = receipt.read_bytes(), receipt.stat().st_mtime_ns
        self.assertEqual(self.initialize(), {'assembler-demo': 'already_initialized', 'assembler-essentials': 'installed'})
        self.assertFalse(self.demo.exists())
        self.assertEqual((receipt.read_bytes(), receipt.stat().st_mtime_ns), before)
        self.assertTrue(self.essentials.is_dir())

    def test_existing_essentials_collection_preserved(self):
        self.essentials.mkdir(parents=True)
        custom = self.essentials / 'custom.txt'
        custom.write_bytes(b'keep me\r\n')
        self.assertEqual(self.initialize(), {'assembler-demo': 'installed', 'assembler-essentials': 'preserved_existing'})
        self.assertEqual(list(self.essentials.iterdir()), [custom])
        self.assertEqual(custom.read_bytes(), b'keep me\r\n')

    def test_modified_and_deleted_essentials_not_repaired(self):
        self.initialize()
        custom = self.essentials / 'appearance/hair/color.txt'
        custom.write_bytes(b'copper\n')
        missing = self.essentials / 'templates/portrait.txt'
        missing.unlink()
        self.assertEqual(self.initialize()['assembler-essentials'], 'already_initialized')
        self.assertEqual(custom.read_bytes(), b'copper\n')
        self.assertFalse(missing.exists())
        shutil.rmtree(self.essentials)
        self.assertEqual(self.initialize()['assembler-essentials'], 'already_initialized')
        self.assertFalse(self.essentials.exists())
        self.assertTrue(self.demo.exists())

    def test_lite_workflow_and_full_adapter_parity(self):
        self.initialize()
        graph = json.loads((ROOT / 'example_workflows/assembler-lite.json').read_text(encoding='utf-8'))
        self.assertEqual(graph['version'], 0.4)
        self.assertEqual(graph['links'], [])
        node, note = graph['nodes']
        self.assertEqual(node['type'], 'WulfgaardAssemblerLite')
        self.assertEqual([p['name'] for p in node['outputs']], ['prompt'])
        enabled, template, seed, control, name, manual = node['widgets_values']
        self.assertIs(enabled, True)
        self.assertEqual(control, 'fixed')
        with patch.dict(sys.modules, {'folder_paths': self.host}):
            full = adapter.WulfgaardAssembler().compose(template, seed, name, manual)
            composed = lite.WulfgaardAssemblerLite().compose(enabled, template, seed, name, manual)
            direct = lite.WulfgaardAssemblerLite().compose(False, template, seed, name, manual)
        self.assertEqual(full['result'][0], GOLDEN)
        self.assertEqual(composed['result'], (GOLDEN,))
        self.assertEqual(direct['result'], (template,))
        self.assertIn(GOLDEN, note['widgets_values'][0])

    def test_missing_essentials_asset_does_not_claim_receipt(self):
        source = self.user.parent / 'package'
        shutil.copytree(ROOT / 'example_libraries', source / 'example_libraries')
        missing = source / 'example_libraries' / SOURCE.name / 'templates/portrait.txt'
        missing.unlink()
        with self.assertRaises(bootstrap.ProvisioningError):
            bootstrap.initialize_storage(self.host, package_root=source)
        self.assertTrue(self.demo.exists())
        self.assertFalse(self.essentials.exists())
        self.assertFalse((self.receipts / 'assembler-essentials.json').exists())
        shutil.copyfile(SOURCE / 'templates/portrait.txt', missing)
        self.assertEqual(bootstrap.initialize_storage(self.host, package_root=source),
                         {'assembler-demo': 'already_initialized', 'assembler-essentials': 'installed'})


if __name__ == '__main__':
    unittest.main()
