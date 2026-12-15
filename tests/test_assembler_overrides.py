"""Manual selection regression: stable addresses, exact RNG and strict errors."""
import json
from pathlib import Path
import random
import tempfile
import unittest
from dataclasses import asdict

from assembler import (OverrideError, ResolutionError, load_library,
                       parse_manual_selections, resolve)


class ManualSelectionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / 'color.txt').write_text('# colors\nred\nblue\n{gold|silver}\n', encoding='utf-8')
        self.library = load_library(self.root)

    def test_blank_and_empty_json(self):
        for text in ('', ' \n ', '{}'):
            self.assertEqual(parse_manual_selections(text), {})

    def test_valid_json(self):
        self.assertEqual(parse_manual_selections('{"1": 2, "2/w3/1": 1}'), {'1': 2, '2/w3/1': 1})

    def test_duplicate_json_keys(self):
        with self.assertRaisesRegex(OverrideError, 'DUPLICATE_OVERRIDE'):
            parse_manual_selections('{"1": 2, "1": 1}')

    def test_bad_json(self):
        for text in ('{', '{"1":}', '['*2000):
            with self.subTest(text=text[:20]), self.assertRaisesRegex(OverrideError, 'INVALID_OVERRIDE_JSON'):
                parse_manual_selections(text)

    def test_wrong_json_type(self):
        for text in ('null', '[]', 'true', '42', '"1"'):
            with self.subTest(text=text), self.assertRaisesRegex(OverrideError, 'INVALID_OVERRIDES'):
                parse_manual_selections(text)

    def test_invalid_addresses(self):
        for address in ('0', '01', '1/2', '1/a0/1', '1/w1', '../1', '1/a1/01', '', '1\n', '1'*4097):
            with self.subTest(address=address[:30]), self.assertRaisesRegex(OverrideError, 'INVALID_OVERRIDE_ADDRESS'):
                resolve('{a|b}', seed=0, manual_selections={address: 1})

    def test_invalid_values(self):
        for value in (True, False, 0, -1, 1.0, '1', None, float('nan'), {}, 10**9):
            with self.subTest(value=value), self.assertRaisesRegex(OverrideError, 'INVALID_OVERRIDE_INDEX'):
                resolve('{a|b}', seed=0, manual_selections={'1': value})

    def test_text_limit(self):
        with self.assertRaisesRegex(OverrideError, 'OVERRIDE_LIMIT'):
            parse_manual_selections(' '*1_000_001)

    def test_count_limit(self):
        with self.assertRaisesRegex(OverrideError, 'OVERRIDE_LIMIT'):
            resolve('', seed=0, manual_selections={str(i): 1 for i in range(1, 10_002)})

    def test_root_override_and_trace(self):
        r = resolve('A {3::red|1::blue} car.', seed=42, manual_selections={'1': 2})
        self.assertEqual(r.text, 'A blue car.')
        s = r.selections[0]
        self.assertEqual((s.address, s.mode, s.selected_index, s.ticket, s.selected_weight, s.total_weight),
                         ('1', 'manual', 1, None, 1, 4))
        self.assertEqual(dict(r.manual_selections), {'1': 2})

    def test_zero_weight_can_be_explicitly_selected(self):
        r = resolve('{0::a|1::b}', seed=0, manual_selections={'1': 1})
        self.assertEqual(r.text, 'a')
        self.assertEqual((r.selections[0].selected_weight, r.selections[0].ticket), (0, None))

    def test_lock_across_seeds(self):
        results = [resolve('{red|blue} {sun|rain}', seed=s, manual_selections={'1': 2}).text for s in range(40)]
        self.assertEqual(set(results), {'blue sun', 'blue rain'})

    def test_pin_current_selection_preserves_remaining_stream(self):
        template = '{a|{b|c}} __color__ {x|y} __color__'
        for seed in range(50):
            base = resolve(template, self.library, seed=seed)
            pin = {base.selections[0].address: base.selections[0].selected_index + 1}
            forced = resolve(template, self.library, seed=seed, manual_selections=pin)
            self.assertEqual(base.text, forced.text)
            self.assertEqual(base.selections[1:], forced.selections[1:])

    def test_nested_choice_address(self):
        r = resolve('{red|{blue|green}} {sun|rain}', seed=0,
                    manual_selections={'1': 2, '1/a2/1': 2, '2': 1})
        self.assertEqual(r.text, 'green sun')
        self.assertEqual([s.address for s in r.selections], ['1','1/a2/1','2'])

    def test_nested_wildcard_and_repeat_addresses(self):
        r = resolve('__color__/__color__', self.library, seed=0,
                    manual_selections={'1': 3, '1/w3/1': 2, '2': 1})
        self.assertEqual(r.text, 'silver/red')
        self.assertEqual([s.address for s in r.selections], ['1','1/w3/1','2'])
        self.assertEqual(r.selections[0].entry_line, 4)
        self.assertEqual(r.selections[1].location.line, 4)

    def test_literal_edit_does_not_shift_addresses(self):
        for text in ('{a|b}{c|d}', 'New prose {a|b} more prose {c|d}.'):
            r = resolve(text, seed=0, manual_selections={'2': 2})
            self.assertEqual([s.address for s in r.selections], ['1','2'])
            self.assertEqual(r.selections[-1].selected_index, 1)

    def test_out_of_range_has_location(self):
        with self.assertRaises(ResolutionError) as caught:
            resolve('line\n{a|b}', seed=0, manual_selections={'1': 3})
        self.assertEqual((caught.exception.code, caught.exception.line, caught.exception.column), ('OVERRIDE_OUT_OF_RANGE',2,1))

    def test_unreached_nested_override(self):
        with self.assertRaisesRegex(ResolutionError, 'UNREACHED_OVERRIDE'):
            resolve('{a|{b|c}}', seed=0, manual_selections={'1': 1, '1/a2/1': 2})

    def test_unknown_address(self):
        with self.assertRaisesRegex(ResolutionError, 'UNREACHED_OVERRIDE'):
            resolve('literal', seed=0, manual_selections={'1': 1})

    def test_manually_selected_bad_branch_still_fails(self):
        with self.assertRaisesRegex(ResolutionError, 'MISSING_WILDCARD'):
            resolve('{ok|0::__missing__}', seed=0, manual_selections={'1': 2})

    def test_manually_selected_cycle_still_fails(self):
        (self.root / 'cycle.txt').write_text('ok\n__cycle__\n', encoding='utf-8')
        with self.assertRaisesRegex(ResolutionError, 'CIRCULAR_REFERENCE'):
            resolve('__cycle__', load_library(self.root), seed=0, manual_selections={'1': 2})

    def test_mapping_unchanged_and_rng_isolated(self):
        overrides = {'2': 1, '1': 2}
        state = random.getstate()
        r = resolve('{a|b}{x|y}', seed=0, manual_selections=overrides)
        self.assertEqual(overrides, {'2': 1, '1': 2})
        self.assertEqual(state, random.getstate())
        self.assertEqual(json.loads(json.dumps(asdict(r)))['manual_selections'], [['1', 2], ['2', 1]])

    def test_empty_overrides_preserve_random_behavior(self):
        for seed in range(20):
            self.assertEqual(resolve('__color__ {a|b}', self.library, seed=seed),
                             resolve('__color__ {a|b}', self.library, seed=seed, manual_selections={}))


if __name__ == '__main__':
    unittest.main()
