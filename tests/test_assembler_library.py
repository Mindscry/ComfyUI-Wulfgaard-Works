"""Phase I-B acceptance and regression tests; no ComfyUI or external libraries."""

from dataclasses import FrozenInstanceError
import hashlib
import os
from pathlib import Path
import random
import shutil
import tempfile
import unittest
from unittest.mock import patch

from assembler import LibraryError, LibraryLimits, WildcardEntry, load_library, parse_template


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "wildcards"
        self.root.mkdir()

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
        return path

    def assert_library_error(self, code, action=None):
        with self.assertRaises(LibraryError) as caught:
            (action or (lambda: load_library(self.root)))()
        self.assertEqual(caught.exception.code, code)
        return caught.exception

    def test_lib001_plain_text(self):
        self.write("hair_color.txt", "platinum blonde\nmidnight black\nauburn\nsilver\n")
        library = load_library(self.root)
        self.assertEqual(library.entry_count, 4)
        self.assertEqual(library.lookup("hair_color").entries,
                         tuple(WildcardEntry(text, i) for i, text in enumerate(
                             ("platinum blonde", "midnight black", "auburn", "silver"), 1)))

    def test_lib002_nested_folders_and_parser_interoperability(self):
        self.write("appearance/hair/color.txt", "silver")
        node = parse_template("__appearance/hair/color__").children[0]
        self.assertEqual(load_library(self.root).lookup(node.name).relative_path,
                         "appearance/hair/color.txt")

    def test_lib003_blank_comment_and_physical_line_numbers(self):
        self.write("color.txt", "# header\r\n \t\r\n  red  \r\n  # comment\rblue # inline\n\n")
        self.assertEqual(load_library(self.root).lookup("color").entries,
                         (WildcardEntry("  red  ", 3), WildcardEntry("blue # inline", 5)))

    def test_lib004_unicode_bom_and_extension(self):
        self.write("髪/色.TXT", "\ufeff銀色 — café 🐺\n")
        item = load_library(self.root).lookup("髪/色")
        self.assertEqual(item.entries[0].text, "銀色 — café 🐺")

    def test_lib005_duplicates_are_distinct_entries(self):
        self.write("color.txt", "red\nred\nblue")
        self.assertEqual(load_library(self.root).lookup("color").entries,
                         (WildcardEntry("red", 1), WildcardEntry("red", 2), WildcardEntry("blue", 3)))

    def test_lib006_nested_expressions_remain_raw(self):
        self.write("outfit.txt", "{3::red|blue} jacket with __accessory__\n{unclosed")
        self.assertEqual([e.text for e in load_library(self.root).lookup("outfit").entries],
                         ["{3::red|blue} jacket with __accessory__", "{unclosed"])

    def test_lib007_case_insensitive_exact_match(self):
        self.write("Appearance/Hair Color.TXT", "silver")
        library = load_library(self.root)
        self.assertEqual(library.lookup("APPEARANCE/hair color").name, "Appearance/Hair Color")
        self.assert_library_error("MISSING_WILDCARD", lambda: library.lookup("hair color"))

    def test_lib008_casefold_collision(self):
        self.write("Straße.txt", "one")
        self.write("STRASSE.TXT", "two")
        if len(list(self.root.iterdir())) < 2:
            self.skipTest("filesystem conflates these names")
        error = self.assert_library_error("DUPLICATE_NAME")
        self.assertIn("STRASSE.TXT", error.message)
        self.assertEqual(error.path, "Straße.txt")

    def test_lib009_invalid_filename(self):
        self.write("bad__name.txt", "red")
        self.assert_library_error("INVALID_NAME")

    def test_lib010_invalid_lookup_names(self):
        library = load_library(self.root)
        for name in ("../color", "/color", "a//b", "a\\b", "a/*", "a__b", "", "__color__"):
            with self.subTest(name=name):
                self.assert_library_error("INVALID_NAME", lambda: library.lookup(name))

    def test_lib011_missing_reference(self):
        error = self.assert_library_error("MISSING_WILDCARD", lambda: load_library(self.root).lookup("missing"))
        self.assertEqual(error.path, "missing")

    def test_lib012_invalid_encoding(self):
        self.write("color.txt", b"red\n\xff")
        self.assert_library_error("INVALID_ENCODING")

    def test_lib013_empty_files(self):
        for content in (b"", b" \n# nothing\n", b"\xef\xbb\xbf"):
            with self.subTest(content=content):
                self.write("color.txt", content)
                self.assert_library_error("EMPTY_WILDCARD")

    def test_lib014_empty_library_and_ignored_formats(self):
        self.write("README.md", "# docs")
        self.write("ignored.json", b"\xff")
        self.write("ignored.yaml", "foo: bar")
        self.write("nested.txt/notes.md", "directory, not wildcard")
        library = load_library(self.root)
        self.assertEqual((len(library.files), library.entry_count, library.byte_count), (0, 0, 0))

    def test_lib015_bad_root(self):
        path = self.write("not_a_directory.txt", "text")
        for root in (path, self.root / "missing"):
            with self.subTest(root=root):
                self.assert_library_error("INVALID_ROOT", lambda: load_library(root))

    def test_lib016_discovery_and_revision_are_order_independent(self):
        self.write("z.txt", "z")
        self.write("b/a.txt", "a")
        self.write("A.txt", "A")
        library = load_library(self.root)
        self.assertEqual(list(library.files), ["a", "b/a", "z"])
        second = Path(self.temp.name) / "second"
        second.mkdir()
        for name in ("A.txt", "b/a.txt", "z.txt"):
            dest = second / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.root / name, dest)
        self.assertEqual(load_library(second).revision, library.revision)

    def test_lib017_refresh_detects_same_size_same_timestamp_edit(self):
        path = self.write("color.txt", "red")
        old = load_library(self.root)
        original_stat = path.stat()
        path.write_bytes(b"tan")
        os.utime(path, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
        new = load_library(self.root)
        self.assertNotEqual(old.revision, new.revision)
        self.assertEqual(old.lookup("color").entries[0].text, "red")
        self.assertEqual(new.lookup("color").entries[0].text, "tan")

    def test_lib018_revision_tracks_add_delete_rename_and_comment(self):
        base = load_library(self.root).revision
        path = self.write("color.txt", "red")
        first = load_library(self.root).revision
        self.assertNotEqual(first, base)
        path.rename(self.root / "shade.txt")
        renamed = load_library(self.root).revision
        self.assertNotEqual(first, renamed)
        path = self.write("shade.txt", "red\n# comment")
        self.assertNotEqual(renamed, load_library(self.root).revision)
        path.unlink()
        self.assertEqual(base, load_library(self.root).revision)

    def test_lib019_immutable_snapshot_and_entries(self):
        self.write("color.txt", "red")
        library = load_library(self.root)
        with self.assertRaises(TypeError):
            library.files["new"] = library.lookup("color")
        with self.assertRaises(FrozenInstanceError):
            library.revision = "new"
        with self.assertRaises(FrozenInstanceError):
            library.lookup("color").entries[0].text = "blue"

    def test_lib020_source_bytes_and_digest(self):
        raw = b"\xef\xbb\xbfred\r\nblue\n"
        path = self.write("color.txt", raw)
        library = load_library(self.root)
        self.assertEqual(library.byte_count, len(raw))
        self.assertEqual(library.lookup("color").sha256, hashlib.sha256(raw).hexdigest())
        self.assertEqual(path.read_bytes(), raw)

    def make_link(self, path, target, directory=False):
        try:
            path.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation not permitted on this host")

    def test_lib021_file_symlink_rejected(self):
        outside = Path(self.temp.name) / "secret.txt"
        outside.write_bytes(b"outside")
        self.make_link(self.root / "alias.txt", outside)
        self.assert_library_error("LINK_NOT_ALLOWED")

    def test_lib022_directory_symlink_rejected(self):
        outside = Path(self.temp.name) / "other"
        outside.mkdir()
        (outside / "secret.txt").write_bytes(b"outside")
        self.make_link(self.root / "alias", outside, directory=True)
        self.assert_library_error("LINK_NOT_ALLOWED")

    def test_lib023_dangling_and_internal_links_rejected(self):
        target = self.write("target.txt", "red")
        link = self.root / "alias.txt"
        self.make_link(link, target)
        self.assert_library_error("LINK_NOT_ALLOWED")
        target.unlink()
        self.assert_library_error("LINK_NOT_ALLOWED")

    def test_lib024_explicit_root_alias_is_authorized(self):
        self.write("color.txt", "red")
        alias = Path(self.temp.name) / "root_alias"
        self.make_link(alias, self.root, directory=True)
        self.assertEqual(load_library(alias).root, self.root.resolve())

    def test_lib025_file_count_limit(self):
        self.write("a.txt", "a")
        self.write("b.txt", "b")
        self.assert_library_error("FILE_COUNT_LIMIT", lambda: load_library(self.root, limits=LibraryLimits(max_files=1)))

    def test_lib026_file_size_limit(self):
        self.write("a.txt", "12345")
        self.assert_library_error("FILE_SIZE_LIMIT", lambda: load_library(self.root, limits=LibraryLimits(max_file_bytes=4)))
        self.assertEqual(load_library(self.root, limits=LibraryLimits(max_file_bytes=5)).byte_count, 5)

    def test_lib027_total_size_limit(self):
        self.write("a.txt", "123")
        self.write("b.txt", "456")
        self.assert_library_error("TOTAL_SIZE_LIMIT", lambda: load_library(self.root, limits=LibraryLimits(max_total_bytes=5)))
        self.assertEqual(load_library(self.root, limits=LibraryLimits(max_total_bytes=6)).byte_count, 6)

    def test_lib028_entry_limit(self):
        self.write("a.txt", "red\nred")
        self.write("b.txt", "blue")
        self.assert_library_error("ENTRY_LIMIT", lambda: load_library(self.root, limits=LibraryLimits(max_entries=2)))
        self.assertEqual(load_library(self.root, limits=LibraryLimits(max_entries=3)).entry_count, 3)

    def test_lib029_discovery_limit_counts_non_txt(self):
        self.write("a.md", "a")
        self.write("b.md", "b")
        self.assert_library_error("DISCOVERY_LIMIT", lambda: load_library(self.root, limits=LibraryLimits(max_discovery_items=1)))

    def test_lib030_invalid_limits(self):
        for bad in (0, -1, True, 1.5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                LibraryLimits(max_entries=bad)
        with self.assertRaises(TypeError):
            load_library(self.root, limits=None)

    def test_lib031_unreadable_file_diagnostic(self):
        self.write("a.txt", "a")
        with patch.object(Path, "open", side_effect=PermissionError("denied")):
            error = self.assert_library_error("READ_FAILED")
            self.assertEqual(error.path, "a.txt")

    def test_lib032_discovery_error_diagnostic(self):
        with patch("assembler.library.os.scandir", side_effect=PermissionError("denied")):
            self.assert_library_error("DISCOVERY_FAILED")

    def test_lib033_no_global_random_changes(self):
        self.write("a.txt", "a\nb")
        before = random.getstate()
        load_library(self.root)
        self.assertEqual(before, random.getstate())

    def test_lib034_non_newline_unicode_preserved(self):
        self.write("a.txt", "alpha\u2028beta\vomega\n")
        self.assertEqual(load_library(self.root).lookup("a").entries,
                         (WildcardEntry("alpha\u2028beta\vomega", 1),))

    def test_lib035_nonregular_txt_rejected(self):
        if not hasattr(os, "mkfifo"):
            self.skipTest("FIFO unavailable on this platform")
        os.mkfifo(self.root / "pipe.txt")
        self.assert_library_error("NOT_REGULAR_FILE")

    def test_lib036_independent_libraries(self):
        self.write("a.txt", "red")
        first = load_library(self.root)
        second_root = Path(self.temp.name) / "second"
        second_root.mkdir()
        (second_root / "a.txt").write_bytes(b"blue")
        second = load_library(second_root)
        self.assertEqual(first.lookup("a").entries[0].text, "red")
        self.assertEqual(second.lookup("a").entries[0].text, "blue")


if __name__ == "__main__":
    unittest.main()
