import io
import os
import re
import unittest
from unittest.mock import patch
from branding.banner import render_banner, print_banner
from branding.wolf_pixels import WOLVES

ANSI = re.compile(r'\x1b\[[0-9;]*m')

class BannerTests(unittest.TestCase):
    def test_pixel_dimensions(self):
        for size, rows in WOLVES.items():
            self.assertEqual(len(rows), size)
            self.assertTrue(all(len(row) == size for row in rows))
            self.assertTrue(all(set(row) <= set('.01234567') for row in rows))
    def test_wide(self):
        for size in (32,40,48):
            text = render_banner(version='1.0', node_count=7, failed_count=0, size=size, columns=110)
            self.assertIn('▀',text)
            self.assertIn('7 nodes',text)
            self.assertEqual(len(text.splitlines()),size//2)
            self.assertLessEqual(max(map(len,ANSI.sub('',text).splitlines())),110)
    def test_narrow(self):
        for width in (40,55,70,80):
            text = render_banner(columns=width)
            self.assertLessEqual(max(map(len,ANSI.sub('',text).splitlines())),width)
    def test_plain(self):
        text = render_banner(color=False, failed_count=1)
        self.assertNotIn('\x1b',text)
        self.assertNotIn('▀',text)
        self.assertIn('1 failed',text)
    def test_no_color_override(self):
        out = io.StringIO()
        with patch.dict(os.environ,{'NO_COLOR':'','WULFGAARD_FORCE_COLOR':'1'},clear=True):
            print_banner(stream=out)
        self.assertNotIn('\x1b',out.getvalue())
    def test_redirected(self):
        out=io.StringIO()
        with patch.dict(os.environ,{},clear=True):
            print_banner(stream=out)
        self.assertNotIn('\x1b',out.getvalue())
    def test_force(self):
        out=io.StringIO()
        with patch.dict(os.environ,{},clear=True):
            print_banner(stream=out,force_color=True)
        self.assertIn('\x1b',out.getvalue())
    def test_disable(self):
        out=io.StringIO()
        with patch.dict(os.environ,{'WULFGAARD_NO_BANNER':'1'}):
            print_banner(stream=out)
        self.assertEqual(out.getvalue(),'')
    def test_broken_stream(self):
        class Broken:
            def write(self, text): raise OSError('test')
        print_banner(stream=Broken())

if __name__ == '__main__':
    unittest.main()
