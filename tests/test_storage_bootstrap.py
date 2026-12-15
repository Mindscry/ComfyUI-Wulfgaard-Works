"""First-start provisioning against temporary host roots; no real user writes."""
import importlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "_ww_storage_test"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package
bootstrap = importlib.import_module(f"{PACKAGE}.storage.bootstrap")
adapter = importlib.import_module(f"{PACKAGE}.nodes.assembler")


class StorageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        # Match the canonical root used by bootstrap._system_root. A host
        # temporary directory can be reached through an alias (e.g. Windows
        # short names); the fault-injection path must use the same spelling.
        self.base = Path(temp.name).resolve(strict=True)
        self.user = self.base / "relocated user"
        self.root = self.user / "__wulfgaard_works"
        self.libraries = self.root / "assembler" / "libraries"
        self.demo = self.libraries / "ASSEMBLER DEMO"
        self.config = self.root / "config.json"
        self.receipt = self.root / "initialization" / "assembler-demo.json"
        self.host = types.ModuleType("folder_paths")
        self.host.get_user_directory = lambda: str(self.user)
        self.host.get_system_user_directory = lambda name: str(self.user / ("__" + name))

    def init(self, package_root=ROOT):
        return bootstrap.initialize_storage(self.host, package_root=package_root)

    def assert_status(self, status):
        result = self.init()
        self.assertEqual(set(result), {"assembler-demo", "assembler-essentials"})
        self.assertEqual(result["assembler-demo"], status)

    def source_copy(self):
        source = self.base / "package"
        shutil.copytree(ROOT / "example_libraries", source / "example_libraries")
        return source

    def link(self, path, target, directory=False):
        try:
            path.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"Symlink creation unavailable: {exc}")

    def test_fresh_install_exact_bytes(self):
        self.assert_status("installed")
        self.assertEqual(json.loads(self.config.read_text()), {"schema_version": 1})
        receipt = json.loads(self.receipt.read_text())
        self.assertEqual(receipt["state"], "installation_attempted")
        source = ROOT / "example_libraries" / "ASSEMBLER DEMO"
        self.assertEqual(sorted(p.relative_to(self.demo) for p in self.demo.rglob("*.txt")),
                         sorted(p.relative_to(source) for p in source.rglob("*.txt")))
        for p in source.rglob("*.txt"):
            self.assertEqual(p.read_bytes(), (self.demo / p.relative_to(source)).read_bytes())

    def test_installed_example_resolves(self):
        self.init()
        with patch.dict(sys.modules, {"folder_paths": self.host}):
            out = adapter.WulfgaardAssembler().compose(
                "A {3::young|1::elderly} woman with __appearance/hair/color__ hair, wearing __wardrobe/formal__, under __environment/weather__.",
                42, "ASSEMBLER DEMO", '{"2":2,"3":2,"3/w2/1":2}')
        self.assertEqual(out["result"][0], "A young woman with silver hair, wearing a white suit, under snow.")

    def test_second_start_no_file_writes_or_source_access(self):
        self.init()
        original_open = Path.open
        def guard(path, mode="r", *args, **kwargs):
            self.assertFalse(set(mode) & set("wax+"), f"Unexpected write to {path}")
            return original_open(path, mode, *args, **kwargs)
        with patch.object(Path, "open", guard), patch.object(bootstrap, "_source_payloads", side_effect=AssertionError("source accessed")):
            self.assert_status("already_initialized")

    def test_existing_modified_collection_preserved(self):
        self.demo.mkdir(parents=True)
        custom = self.demo / "custom.txt"
        custom.write_bytes(b"original\r\n")
        self.assert_status("preserved_existing")
        self.assertEqual(list(self.demo.iterdir()), [custom])
        self.assertEqual(custom.read_bytes(), b"original\r\n")
        self.assertEqual(json.loads(self.receipt.read_text())["state"], "existing_collection")

    def test_existing_empty_collection_preserved(self):
        self.demo.mkdir(parents=True)
        self.assert_status("preserved_existing")
        self.assertEqual(list(self.demo.iterdir()), [])

    def test_edit_and_delete_starter_file_not_repaired(self):
        self.init()
        hair = self.demo / "appearance/hair/color.txt"
        hair.write_bytes(b"copper\n")
        weather = self.demo / "environment/weather.txt"
        weather.unlink()
        self.assert_status("already_initialized")
        self.assertEqual(hair.read_bytes(), b"copper\n")
        self.assertFalse(weather.exists())

    def test_deleted_collection_not_resurrected(self):
        self.init()
        shutil.rmtree(self.demo)
        self.assert_status("already_initialized")
        self.assertFalse(self.demo.exists())

    def test_deleted_preexisting_collection_not_resurrected(self):
        self.demo.mkdir(parents=True)
        self.init()
        self.demo.rmdir()
        self.assert_status("already_initialized")
        self.assertFalse(self.demo.exists())

    def test_existing_config_bytes_preserved(self):
        self.root.mkdir(parents=True)
        data = b'{"schema_version":1,"operator_setting":"keep me"}\r\n'
        self.config.write_bytes(data)
        self.assert_status("installed")
        self.assertEqual(self.config.read_bytes(), data)

    def test_bad_config_not_overwritten(self):
        self.root.mkdir(parents=True)
        for data in (b'{broken', b'{"schema_version":99}', b'{"schema_version":true}', b'[]'):
            with self.subTest(data=data):
                self.config.write_bytes(data)
                with self.assertRaises(bootstrap.ProvisioningError):
                    self.init()
                self.assertEqual(self.config.read_bytes(), data)
                self.assertFalse(self.demo.exists())

    def test_unrelated_collections_untouched(self):
        other = self.libraries / "BLACK FOX"
        other.mkdir(parents=True)
        file = other / "operative.txt"
        file.write_bytes(b"DEADLOCK\n")
        self.init()
        self.assertEqual(file.read_bytes(), b"DEADLOCK\n")
        self.assertEqual(list(other.iterdir()), [file])

    def test_old_host_fallback(self):
        del self.host.get_system_user_directory
        self.assert_status("installed")
        self.assertTrue(self.demo.is_dir())

    def test_host_path_disagreement_rejected(self):
        outside = self.base / "outside"
        self.host.get_system_user_directory = lambda name: str(outside)
        with self.assertRaisesRegex(bootstrap.ProvisioningError, "differs"):
            self.init()
        self.assertFalse(outside.exists())
        self.assertFalse(self.user.exists())

    def test_system_root_link_rejected(self):
        self.user.mkdir()
        outside = self.base / "outside"
        outside.mkdir()
        self.link(self.root, outside, True)
        with self.assertRaisesRegex(bootstrap.ProvisioningError, "Link or reparse"):
            self.init()
        self.assertEqual(list(outside.iterdir()), [])

    def test_library_parent_link_rejected(self):
        self.libraries.parent.mkdir(parents=True)
        outside = self.base / "outside"
        outside.mkdir()
        self.link(self.libraries, outside, True)
        with self.assertRaises(bootstrap.ProvisioningError):
            self.init()
        self.assertEqual(list(outside.iterdir()), [])

    def test_demo_link_rejected_before_claim(self):
        self.libraries.mkdir(parents=True)
        outside = self.base / "outside"
        outside.mkdir()
        self.link(self.demo, outside, True)
        with self.assertRaises(bootstrap.ProvisioningError):
            self.init()
        self.assertFalse(self.receipt.exists())
        self.assertEqual(list(outside.iterdir()), [])

    def test_config_link_rejected(self):
        self.root.mkdir(parents=True)
        outside = self.base / "config.json"
        outside.write_text('{"schema_version":1}')
        self.link(self.config, outside)
        with self.assertRaises(bootstrap.ProvisioningError):
            self.init()
        self.assertEqual(outside.read_text(), '{"schema_version":1}')
        self.assertFalse(self.demo.exists())

    def test_receipt_link_rejected(self):
        self.receipt.parent.mkdir(parents=True)
        outside = self.base / "receipt.json"
        outside.write_text('{}')
        self.link(self.receipt, outside)
        with self.assertRaises(bootstrap.ProvisioningError):
            self.init()
        self.assertEqual(outside.read_text(), '{}')
        self.assertFalse(self.demo.exists())

    def test_missing_source_does_not_claim_then_retry(self):
        source = self.source_copy()
        missing = source / "example_libraries/ASSEMBLER DEMO/appearance/hair/color.txt"
        data = missing.read_bytes()
        missing.unlink()
        with self.assertRaises(bootstrap.ProvisioningError):
            self.init(source)
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.demo.exists())
        missing.write_bytes(data)
        self.assertEqual(self.init(source), {"assembler-demo": "installed", "assembler-essentials": "installed"})

    def test_linked_source_rejected(self):
        source = self.source_copy()
        file = source / "example_libraries/ASSEMBLER DEMO/appearance/hair/color.txt"
        file.unlink()
        outside = self.base / "unapproved.txt"
        outside.write_bytes(b"not shipped")
        self.link(file, outside)
        with self.assertRaises(bootstrap.ProvisioningError):
            self.init(source)
        self.assertFalse(self.receipt.exists())
        self.assertFalse(self.demo.exists())

    def test_unlisted_source_files_not_copied(self):
        source = self.source_copy()
        (source / "example_libraries/ASSEMBLER DEMO/extra.txt").write_text("not on allowlist")
        self.init(source)
        self.assertFalse((self.demo / "extra.txt").exists())

    def test_interrupted_copy_preserved_no_merge(self):
        original_open = Path.open
        def fail_copy(path, mode="r", *args, **kwargs):
            if path == self.demo / "environment/weather.txt" and mode == "xb":
                raise OSError("simulated disk failure")
            return original_open(path, mode, *args, **kwargs)
        with patch.object(Path, "open", fail_copy):
            with self.assertRaisesRegex(OSError, "simulated disk failure"):
                self.init()
        self.assertTrue(self.receipt.exists())
        self.assertTrue((self.demo / "appearance/hair/color.txt").exists())
        self.assert_status("already_initialized")
        self.assertFalse((self.demo / "environment/weather.txt").exists())

    def test_bad_receipt_not_overwritten(self):
        self.init()
        shutil.rmtree(self.demo)
        self.receipt.write_bytes(b'{}')
        with self.assertRaises(bootstrap.ProvisioningError):
            self.init()
        self.assertEqual(self.receipt.read_bytes(), b'{}')
        self.assertFalse(self.demo.exists())

    def test_startup_no_host_no_filesystem(self):
        with patch.dict(sys.modules, {"folder_paths": None}), patch.object(bootstrap, "initialize_storage", side_effect=AssertionError("host unavailable")) as call:
            bootstrap.initialize_on_startup()
            call.assert_not_called()

    def test_startup_failure_warns_without_raising(self):
        self.root.parent.mkdir(parents=True)
        self.root.write_text("not a directory")
        with patch.dict(sys.modules, {"folder_paths": self.host}), self.assertLogs("Wulfgaard Works", "WARNING") as logs:
            bootstrap.initialize_on_startup()
        self.assertIn("Instruments remain available", logs.output[0])
        self.assertEqual(self.root.read_text(), "not a directory")

    def test_package_registration_and_startup_integration(self):
        for failure in (False, True):
            with self.subTest(failure=failure):
                if failure:
                    shutil.rmtree(self.root)
                    self.root.write_text("blocked")
                name = "_ww_bootstrap_registration_" + str(failure)
                fake = {"folder_paths": self.host}
                for module, cls in (("upscale_calculator", "KREAUpscaleCalculator"),
                                    ("resolution_controller", "KREAResolutionController"),
                                    ("resolution_controller_simple", "WulfgaardResolutionControllerSimple")):
                    key = f"{name}.nodes.{module}"
                    fake[key] = types.ModuleType(key)
                    setattr(fake[key], cls, type(cls, (), {}))
                branding = types.ModuleType(f"{name}.branding")
                branding.print_banner = lambda **kwargs: None
                fake[branding.__name__] = branding
                spec = importlib.util.spec_from_file_location(name, ROOT / "__init__.py", submodule_search_locations=[str(ROOT)])
                pkg = importlib.util.module_from_spec(spec)
                fake[name] = pkg
                with patch.dict(sys.modules, fake):
                    if failure:
                        with self.assertLogs("Wulfgaard Works", "WARNING"):
                            spec.loader.exec_module(pkg)
                    else:
                        spec.loader.exec_module(pkg)
                        self.assertTrue(self.demo.is_dir())
                    self.assertEqual(set(pkg.NODE_CLASS_MAPPINGS), {
                        "KREAStudioUpscaleCalculator", "KREAStudioResolutionController",
                        "WulfgaardResolutionControllerSimple", "WulfgaardAssembler", "WulfgaardAssemblerLite"})


if __name__ == "__main__":
    unittest.main()
