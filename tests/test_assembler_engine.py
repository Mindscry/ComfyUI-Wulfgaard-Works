"""Phase I-C: exact selection, golden resolutions, laziness and resource bounds."""

from collections import Counter
from dataclasses import FrozenInstanceError, asdict
from decimal import Decimal, localcontext
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from assembler import (ENGINE_VERSION, MAX_SEED, ResolutionError, ResolutionLimits,
                       load_library, resolve)
from assembler.selection import _integer_weights, _ticket, _weighted_pick


class ScriptedBits:
    """Force the random-bit stream to hit specific ticket boundaries."""
    def __init__(self, *values):
        self.values = iter(values)
        self.calls = []

    def getrandbits(self, bits):
        self.calls.append(bits)
        return next(self.values)


class SelectionMathTests(unittest.TestCase):
    def test_exact_decimal_ratios(self):
        self.assertEqual(_integer_weights(tuple(map(Decimal, (".25", "1.50", "0", ".5")))),
                         (1, 6, 0, 2))

    def test_scale_invariance(self):
        for seed in range(40):
            a = resolve("{3::a|1::b}", seed=seed)
            b = resolve("{0.3::a|0.1::b}", seed=seed)
            self.assertEqual(a.text, b.text)
            self.assertEqual(a.selections[0].ticket, b.selections[0].ticket)

    def test_decimal_context_independence(self):
        weights = tuple(map(Decimal, (".0000000000000000000000000001", "9999999999999999999999999")))
        expected = (1, 9999999999999999999999999 * 10**28)
        with localcontext() as ctx:
            ctx.prec = 2
            self.assertEqual(_integer_weights(weights), expected)
            self.assertEqual(resolve("{0.0000000000000000001::tiny|1::large}", seed=7).selections[0].total_weight,
                             10**19 + 1)

    def test_rejection_not_modulo(self):
        rng = ScriptedBits(7, 6, 5, 4)
        self.assertEqual(_ticket(rng, 5), 4)
        self.assertEqual(rng.calls, [3, 3, 3, 3])

    def test_single_ticket_consumes_no_random_bits(self):
        rng = ScriptedBits()
        self.assertEqual(_ticket(rng, 1), 0)
        self.assertEqual(rng.calls, [])
        self.assertEqual(_weighted_pick(rng, (Decimal(0), Decimal(9))), (1, 0, 1, 1))

    def test_exact_interval_boundaries(self):
        weights = tuple(map(Decimal, ("0", "3", "0", "2")))
        for ticket in range(5):
            expected = (1, ticket, 3, 5) if ticket < 3 else (3, ticket, 2, 5)
            self.assertEqual(_weighted_pick(ScriptedBits(ticket), weights), expected)

    def test_power_of_two_uses_exact_bit_count(self):
        rng = ScriptedBits(7)
        self.assertEqual(_ticket(rng, 8), 7)
        self.assertEqual(rng.calls, [3])

    def test_invalid_ticket_range(self):
        with self.assertRaises(ValueError):
            _ticket(ScriptedBits(), 0)

    def test_weighted_distribution_smoke(self):
        counts = Counter(resolve("{3::a|1::b|0::c}", seed=s).text for s in range(4096))
        self.assertEqual(counts['c'], 0)
        self.assertLess(abs(counts['a'] / 4096 - .75), .035)


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def file(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode('utf-8'))

    def library(self):
        return load_library(self.root)

    def assert_error(self, code, template, library=None, **kwargs):
        with self.assertRaises(ResolutionError) as caught:
            resolve(template, library, seed=0, **kwargs)
        self.assertEqual(caught.exception.code, code)
        return caught.exception

    def fixture(self):
        self.file('hair/color.txt', '# colors\nblack\nsilver\nred\n')
        self.file('formal.txt', 'a black dress\na {navy|white} suit\n')
        return ('A {3::young|1::elderly} woman with __hair/color__ hair, wearing '
                '{a {red|blue} jacket|__formal__}.', self.library())

    def test_golden_fixture(self):
        template, library = self.fixture()
        expected = {
            0: ('A elderly woman with silver hair, wearing a navy suit.', [3, 1, 1, 1, 0], 14),
            1: ('A young woman with red hair, wearing a white suit.', [0, 2, 1, 1, 1], 14),
            42: ('A young woman with black hair, wearing a blue jacket.', [2, 0, 0, 1], 13),
            8192: ('A young woman with silver hair, wearing a navy suit.', [2, 1, 1, 1, 0], 14),
            827194: ('A young woman with silver hair, wearing a red jacket.', [0, 1, 0, 0], 13),
            MAX_SEED: ('A young woman with black hair, wearing a blue jacket.', [0, 0, 0, 1], 13),
        }
        for seed, (text, tickets, evaluations) in expected.items():
            with self.subTest(seed=seed):
                result = resolve(template, library, seed=seed)
                self.assertEqual((result.text, [x.ticket for x in result.selections], result.evaluations),
                                 (text, tickets, evaluations))
                self.assertEqual(result.composition_seed, seed)
                self.assertEqual(result.engine_version, ENGINE_VERSION)
                self.assertEqual(result.library_revision, library.revision)
        self.assertEqual(library.revision, '19b022e7687045ee3ad07de81f805f014c1ba746f78c199415a7f4591cd2d515')

    def test_literal_unicode_multiline_and_escapes(self):
        self.assertEqual(resolve('  雪\n\\{x\\} \\__color\\__ | 🐺  ', seed=0).text,
                         '  雪\n{x} __color__ | 🐺  ')

    def test_empty_template(self):
        result = resolve('', seed=0)
        self.assertEqual((result.text, result.evaluations, result.selections), ('', 0, ()))
        self.assertIsNone(result.library_revision)

    def test_empty_library_is_valid(self):
        library = self.library()
        self.assertEqual(resolve('plain', library, seed=0).library_revision, library.revision)

    def test_repeatability(self):
        template, library = self.fixture()
        self.assertEqual(resolve(template, library, seed=19), resolve(template, library, seed=19))

    def test_global_rng_untouched_success_and_failure(self):
        before = random.getstate()
        resolve('{a|b}', seed=1)
        self.assert_error('MISSING_WILDCARD', '{a|b} __missing__')
        self.assertEqual(random.getstate(), before)

    def test_hash_seed_independence(self):
        code = ('from assembler import resolve; from dataclasses import asdict; import json; '
                'print(json.dumps(asdict(resolve("{a|b|c}{4::x|1::y}", seed=817)), sort_keys=True))')
        outputs = [subprocess.check_output([sys.executable, '-c', code], text=True,
                    cwd=Path(__file__).resolve().parents[1], env={**os.environ, 'PYTHONHASHSEED': value})
                   for value in ('1', '987', 'random')]
        self.assertEqual(len(set(outputs)), 1)

    def test_seed_validation(self):
        for seed in (-1, MAX_SEED + 1, True, 1.5, '42', None):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                resolve('x', seed=seed)

    def test_type_validation(self):
        for template, library, limits in ((None, None, ResolutionLimits()),
                                           ('x', 'path', ResolutionLimits()), ('x', None, {})):
            with self.assertRaises(TypeError):
                resolve(template, library, seed=0, limits=limits)

    def test_invalid_limits(self):
        for kwargs in ({'max_depth': 129}, {'max_depth': 0}, {'max_evaluations': True},
                       {'max_output_chars': -1}, {'max_source_chars': 0}, {'max_template_chars': 1.5}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                ResolutionLimits(**kwargs)

    def test_zero_weight_branch_never_evaluated(self):
        self.assertEqual(resolve('{0::__missing__|2::ok}', seed=0).text, 'ok')

    def test_dead_branch_syntax_still_validated(self):
        self.assert_error('NEGATIVE_WEIGHT', '{0::{-1::bad|good}|1::ok}')

    def test_unselected_branch_does_not_advance_rng(self):
        for seed in range(30):
            self.assertEqual(resolve('{0::{a|b|c}|1::x}{a|b|c}', seed=seed).text,
                             resolve('x{a|b|c}', seed=seed).text)

    def test_nested_choice_trace_order(self):
        result = resolve('{1::a {x|y}|0::b}', seed=1)
        self.assertEqual(result.text, 'a x')
        self.assertEqual([x.location.span.start for x in result.selections], [0, 6])

    def test_empty_alternative(self):
        self.assertEqual(resolve('a{0::b|1::}c', seed=0).text, 'ac')

    def test_repeated_references_are_independent(self):
        self.file('color.txt', 'red\nblue\n')
        lib = self.library()
        self.assertEqual({resolve('__color__/__color__', lib, seed=s).text for s in range(50)},
                         {'red/red', 'red/blue', 'blue/red', 'blue/blue'})

    def test_duplicates_are_weighted_by_occurrence(self):
        self.file('color.txt', 'red\nred\nred\nblue\ngreen\n')
        lib = self.library()
        counts = Counter(resolve('__color__', lib, seed=s).text for s in range(2048))
        for name, expected in [('red', .6), ('blue', .2), ('green', .2)]:
            self.assertLess(abs(counts[name] / 2048 - expected), .04)

    def test_nested_library_expansion_and_locations(self):
        self.file('a.txt', '#comment\n\nstart __B__\n')
        self.file('b.txt', 'one {1::two|0::three}\n')
        r = resolve('root\n__A__!', self.library(), seed=0)
        self.assertEqual(r.text, 'root\nstart one two!')
        a, b, choice = r.selections
        self.assertEqual((a.location.path, a.location.line, a.location.column, a.entry_line), (None, 2, 1, 3))
        self.assertEqual((b.location.path, b.location.line, b.location.column, b.chain), ('a.txt', 3, 7, ('a',)))
        self.assertEqual((choice.location.path, choice.location.line, choice.location.column, choice.chain),
                         ('b.txt', 1, 5, ('a', 'b')))

    def test_missing_reference_location(self):
        err = self.assert_error('MISSING_WILDCARD', 'ok\n  __missing__', self.library())
        self.assertEqual((err.path, err.line, err.column, err.offset), (None, 2, 3, 5))

    def test_missing_reference_no_library(self):
        self.assert_error('MISSING_WILDCARD', '__missing__')

    def test_nested_missing_reference_chain(self):
        self.file('a.txt', '__b__\n')
        self.file('b.txt', '# ignored\n  __missing__\n')
        err = self.assert_error('MISSING_WILDCARD', '__a__', self.library())
        self.assertEqual((err.path, err.line, err.column, err.chain), ('b.txt', 2, 3, ('a', 'b')))

    def test_invalid_selected_entry_reports_physical_line(self):
        self.file('broken.txt', '# comment\n\n  {bad\n')
        err = self.assert_error('UNCLOSED_CHOICE', '__broken__', self.library())
        self.assertEqual((err.path, err.line, err.column, err.chain), ('broken.txt', 3, 3, ('broken',)))

    def test_unselected_invalid_entry_is_not_parsed(self):
        self.file('broken.txt', '{bad\nOK\n')
        self.assertEqual(resolve('__broken__', self.library(), seed=0).text, 'OK')

    def test_self_cycle_casefolded(self):
        self.file('a.txt', '__A__\n')
        err = self.assert_error('CIRCULAR_REFERENCE', '__a__', self.library())
        self.assertEqual(err.chain, ('a', 'a'))

    def test_indirect_cycle(self):
        self.file('a.txt', '__b__\n')
        self.file('b.txt', '__c__\n')
        self.file('c.txt', '__A__\n')
        err = self.assert_error('CIRCULAR_REFERENCE', '__a__', self.library())
        self.assertEqual(err.chain, ('a', 'b', 'c', 'a'))

    def test_cycle_in_unselected_branch_is_safe(self):
        self.file('a.txt', '{0::__a__|1::ok}\n')
        self.assertEqual(resolve('__a__', self.library(), seed=0).text, 'ok')

    def test_reuse_after_return_not_a_cycle(self):
        self.file('a.txt', '__b__\n')
        self.file('b.txt', 'ok\n')
        self.assertEqual(resolve('__a__ __b__ __a__', self.library(), seed=0).text, 'ok ok ok')

    def test_choice_depth_limit(self):
        self.assert_error('DEPTH_LIMIT', '{{{ok}}}', limits=ResolutionLimits(max_depth=2))
        self.assertEqual(resolve('{{ok}}', seed=0, limits=ResolutionLimits(max_depth=2)).text, 'ok')

    def test_combined_depth_limit(self):
        self.file('a.txt', '{__b__}\n')
        self.file('b.txt', 'ok\n')
        library = self.library()
        self.assert_error('DEPTH_LIMIT', '__a__', library, limits=ResolutionLimits(max_depth=2))
        self.assertEqual(resolve('__a__', library, seed=0, limits=ResolutionLimits(max_depth=3)).text, 'ok')

    def test_max_supported_depth(self):
        s = '{' * 128 + 'x' + '}' * 128
        self.assertEqual(resolve(s, seed=0, limits=ResolutionLimits(max_depth=128)).text, 'x')

    def test_evaluation_limit(self):
        self.assert_error('EVALUATION_LIMIT', '{a}{b}', limits=ResolutionLimits(max_evaluations=3))
        self.assertEqual(resolve('{a}{b}', seed=0, limits=ResolutionLimits(max_evaluations=4)).evaluations, 4)

    def test_output_limit(self):
        self.file('a.txt', 'abc\n')
        lib = self.library()
        self.assert_error('OUTPUT_LIMIT', '__a____a__', lib, limits=ResolutionLimits(max_output_chars=5))
        self.assertEqual(resolve('__a____a__', lib, seed=0, limits=ResolutionLimits(max_output_chars=6)).text, 'abcabc')

    def test_source_budget_counts_repeated_expansion(self):
        self.file('a.txt', '{a|b}\n')
        lib = self.library()
        self.assert_error('SOURCE_LIMIT', '__a____a__', lib, limits=ResolutionLimits(max_source_chars=19))
        self.assertEqual(len(resolve('__a____a__', lib, seed=0, limits=ResolutionLimits(max_source_chars=20)).text), 2)

    def test_root_source_budget(self):
        self.assert_error('SOURCE_LIMIT', 'abcd', limits=ResolutionLimits(max_source_chars=3))

    def test_template_length_limit_root_and_entry(self):
        self.assert_error('TEMPLATE_TOO_LONG', 'abcd', limits=ResolutionLimits(max_template_chars=3))
        self.file('a.txt', '123456\n')
        self.assert_error('TEMPLATE_TOO_LONG', '__a__', self.library(), limits=ResolutionLimits(max_template_chars=5))

    def test_snapshot_isolation_and_no_disk_access(self):
        self.file('a.txt', 'old\n')
        old = self.library()
        self.file('a.txt', 'new\n')
        new = self.library()
        (self.root / 'a.txt').unlink()
        self.assertEqual(resolve('__a__', old, seed=0).text, 'old')
        self.assertEqual(resolve('__a__', new, seed=0).text, 'new')
        self.assertNotEqual(old.revision, new.revision)

    def test_library_revision_does_not_salt_draws(self):
        self.file('a.txt', 'red\nblue\n')
        old = self.library()
        self.file('unrelated.txt', 'unrelated\n')
        new = self.library()
        self.assertEqual(resolve('__a__', old, seed=42).selections, resolve('__a__', new, seed=42).selections)
        self.assertNotEqual(old.revision, new.revision)

    def test_result_is_immutable_and_json_convertible(self):
        result = resolve('{a|b}', seed=0)
        with self.assertRaises(FrozenInstanceError):
            result.text = 'oops'
        with self.assertRaises(FrozenInstanceError):
            result.selections[0].ticket = 3
        self.assertEqual(json.loads(json.dumps(asdict(result)))['text'], result.text)

    def test_trace_uses_relative_paths(self):
        self.file('dir/a.txt', 'ok\n')
        result = resolve('__dir/a__', self.library(), seed=0)
        self.assertEqual(result.selections[0].entry_path, 'dir/a.txt')
        self.assertNotIn(str(self.root), json.dumps(asdict(result)))


if __name__ == '__main__':
    unittest.main()
