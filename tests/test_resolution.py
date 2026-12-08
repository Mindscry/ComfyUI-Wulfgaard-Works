import unittest
from types import SimpleNamespace
from nodes.upscale_calculator import KREAUpscaleCalculator
from nodes.resolution_controller import KREAResolutionController

class Tests(unittest.TestCase):
    def test_calculator(self):
        for native, desired, expected in [(4,'1×',.25),(4,'1.25×',.3125),(4,'1.5×',.375),(4,'2×',.5),(2,'1.5×',.75),(2,'4×',2)]:
            with self.subTest(native=native, desired=desired):
                self.assertEqual(KREAUpscaleCalculator().calculate(SimpleNamespace(scale=native),desired)["result"][0],expected)
    def test_controller(self):
        for shape,mode,scale,mp,edge,expected in [((1,512,512,3),'Scale',1.5,4,3840,(768,768)),((1,1080,1920,3),'Long Edge',2,4,3840,(3840,2160)),((1,1920,1080,3),'Long Edge',2,4,3840,(2160,3840)),((1,1024,4096,3),'Long Edge',2,4,3840,(3840,960)),((1,512,512,3),'Megapixels',2,4,3840,(2000,2000)),((2,1536,2728,3),'Scale',2,4,3840,(5456,3072))]:
            with self.subTest(shape=shape,mode=mode):
                r=KREAResolutionController().calculate(SimpleNamespace(shape=shape),SimpleNamespace(scale=4),mode,scale,mp,edge)
                r = r["result"]
                self.assertEqual(r[:2],expected)
                self.assertEqual(r[5:7],(shape[2]*4,shape[1]*4))
                self.assertAlmostEqual(r[9],r[5]*r[6]*12*shape[0]/1e9)
                self.assertEqual(len(r),len(KREAResolutionController.RETURN_TYPES))
    def test_invalid_models(self):
        for model in [SimpleNamespace(),SimpleNamespace(scale=0),SimpleNamespace(scale=-2),SimpleNamespace(scale=float('nan'))]:
            with self.assertRaises(ValueError):
                KREAUpscaleCalculator().calculate(model,'2×')
    def test_invalid_shape(self):
        with self.assertRaises(ValueError):
            KREAResolutionController().calculate(SimpleNamespace(shape=(512,512,3)),SimpleNamespace(scale=4),'Scale',2,4,3840)

if __name__ == '__main__': unittest.main()
