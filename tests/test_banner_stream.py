import io
import unittest
from unittest.mock import patch
from branding.banner import print_banner


class FakeConsole(io.StringIO):
    def isatty(self): return True
    def fileno(self): return 1


class WrappedConsole(io.StringIO):
    def fileno(self): return 1


class StreamRoutingTests(unittest.TestCase):
    def test_matching_original_console(self):
        wrapper, original = WrappedConsole(), FakeConsole()
        with patch('sys.stdout', wrapper), patch('sys.__stdout__', original), patch.dict('os.environ', {'WULFGAARD_FORCE_COLOR':'1'}, clear=True):
            print_banner()
        self.assertEqual(wrapper.getvalue(), '')
        self.assertIn('\x1b[38;2;', original.getvalue())

    def test_explicit_stream_preserved(self):
        original, captured = FakeConsole(), io.StringIO()
        with patch('sys.__stdout__', original), patch.dict('os.environ', {}, clear=True):
            print_banner(stream=captured)
        self.assertIn('W U L F G A A R D', captured.getvalue())
        self.assertEqual(original.getvalue(), '')

    def test_redirected_stdout_preserved(self):
        original, captured = FakeConsole(), io.StringIO()
        with patch('sys.stdout', captured), patch('sys.__stdout__', original), patch.dict('os.environ', {}, clear=True):
            print_banner()
        self.assertIn('W U L F G A A R D', captured.getvalue())
        self.assertEqual(original.getvalue(), '')
