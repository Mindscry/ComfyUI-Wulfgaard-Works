import unittest
from types import SimpleNamespace
from nodes.preview_context import direct_loader_context
from nodes.resolution_controller import KREAResolutionController
from nodes.upscale_calculator import KREAUpscaleCalculator

class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.prompt = {
            '1': {'class_type': 'UpscaleModelLoader', 'inputs': {'model_name': '4x_remacri.safetensors'}},
            '2': {'class_type': 'LoadImage', 'inputs': {'image': 'wide.png'}},
            '3': {'class_type': 'KREAStudioResolutionController', 'inputs': {'image': ['2',0], 'upscale_model': ['1',0]}},
            '4': {'class_type': 'KREAStudioUpscaleCalculator', 'inputs': {'upscale_model': ['1',0]}},
        }

    def test_payload_context(self):
        r = KREAResolutionController().calculate(SimpleNamespace(shape=(1,1530,5442,3)), SimpleNamespace(scale=4), 'Scale', .25,4,3840,self.prompt,'3')
        d = r['ui']['krea_resolution'][0]
        self.assertEqual(d['loader_context']['image'], {'id':'2','value':'wide.png'})
        self.assertEqual(d['loader_context']['upscale_model'], {'id':'1','value':'4x_remacri.safetensors'})
        self.assertEqual(d['settings']['target_scale'], .25)
        self.assertEqual(r['result'][:2], (1360,382))
        c = KREAUpscaleCalculator().calculate(SimpleNamespace(scale=2), '4×',self.prompt,'4')['ui']['krea_resolution'][0]
        self.assertEqual(c['loader_context']['upscale_model']['id'],'1')
        # Filename must not determine the scale: even a misleading filename
        # cannot override the actual model object's scale.
        self.assertEqual(c['native_scale'],2)

    def test_indirect_and_missing(self):
        self.assertIsNone(direct_loader_context(None,None,'controller'))
        self.prompt['2']['class_type']='SomeOtherImageNode'
        self.assertIsNone(direct_loader_context(self.prompt,'3','controller'))
        self.prompt['1']['inputs']['model_name']=['5',0]
        self.assertIsNone(direct_loader_context(self.prompt,'4','calculator'))

    def test_oversized_still_rejected(self):
        with self.assertRaisesRegex(ValueError,'16384'):
            KREAResolutionController().calculate(SimpleNamespace(shape=(1,1530,5442,3)),SimpleNamespace(scale=4),'Scale',4,4,3840,self.prompt,'3')
