import json
import unittest
from types import SimpleNamespace
from nodes.upscale_calculator import KREAUpscaleCalculator
from nodes.resolution_controller import KREAResolutionController


class PayloadTests(unittest.TestCase):
    def test_calculator_payload(self):
        response = KREAUpscaleCalculator().calculate(SimpleNamespace(scale=4), '1.5×')
        result = response['result']
        data = response['ui']['krea_resolution'][0]
        self.assertEqual(result[:4], (0.375, 4.0, 1.5, 2.25))
        self.assertEqual(data['schema_version'], 1)
        self.assertEqual(data['kind'], 'calculator')
        for key, value in zip(('resize_factor', 'native_scale', 'desired_scale', 'pixel_multiplier', 'summary'), result):
            self.assertEqual(data[key], value)
        json.dumps(response, allow_nan=False)

    def test_controller_payload(self):
        node = KREAResolutionController()
        response = node.calculate(SimpleNamespace(shape=(1, 512, 512, 3)),
                                  SimpleNamespace(scale=4), 'Long Edge', 2, 4, 3840)
        result = response['result']
        data = response['ui']['krea_resolution'][0]
        self.assertEqual(result[:2], (3840, 3840))
        self.assertEqual(data['schema_version'], 1)
        self.assertEqual(data['kind'], 'controller')
        for key, value in zip(node.RETURN_NAMES, result):
            self.assertEqual(data[key], value)
        self.assertIn('Additional conventional resizing required.', data['advisories'])
        json.dumps(response, allow_nan=False)

    def test_large_intermediate(self):
        response = KREAResolutionController().calculate(SimpleNamespace(shape=(2,1536,2728,3)), SimpleNamespace(scale=4), 'Scale', 2, 4, 3840)
        data = response['ui']['krea_resolution'][0]
        self.assertGreater(data['intermediate_buffer_gb'], 1)
        self.assertIn('Intermediate RGB float32 tensor alone is at least 1 GB.', data['advisories'])
