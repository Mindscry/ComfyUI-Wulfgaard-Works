"""The light interface must not fork the full controller's calculations."""
import unittest
from types import SimpleNamespace
from nodes.resolution_controller import KREAResolutionController
from nodes.resolution_controller_simple import WulfgaardResolutionControllerSimple


class SimpleControllerTests(unittest.TestCase):
    def test_public_contract(self):
        full, simple = KREAResolutionController, WulfgaardResolutionControllerSimple
        self.assertEqual(full.INPUT_TYPES(), simple.INPUT_TYPES())
        self.assertEqual(len(full.RETURN_NAMES), 15)
        self.assertEqual(simple.RETURN_NAMES, ('target_width', 'target_height', 'resize_factor'))
        self.assertEqual(simple.RETURN_TYPES, ('INT', 'INT', 'FLOAT'))

    def test_parity(self):
        for w, h in [(512, 512), (5442, 1530), (1672, 2512), (1920, 1080)]:
            for n in (2, 4):
                for mode in ('Scale', 'Megapixels', 'Long Edge'):
                    with self.subTest(w=w,h=h,n=n,mode=mode):
                        args = (SimpleNamespace(shape=(2,h,w,3)),SimpleNamespace(scale=n),mode,.25,4,3840)
                        full = KREAResolutionController().calculate(*args)
                        simple = WulfgaardResolutionControllerSimple().calculate(*args)
                        self.assertEqual(full['result'][:3], simple['result'])
                        self.assertEqual(full['ui'], simple['ui'])

    def test_invalid_target(self):
        with self.assertRaisesRegex(ValueError, '16384'):
            WulfgaardResolutionControllerSimple().calculate(SimpleNamespace(shape=(1,1530,5442,3)),SimpleNamespace(scale=4),'Scale',4,4,3840)
