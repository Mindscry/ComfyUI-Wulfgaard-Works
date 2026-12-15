"""Phase I-A acceptance and regression tests; standard library only."""

from decimal import Decimal
import random
import unittest

from assembler import Choice, Literal, ParseError, Sequence, Span, WildcardReference, parse_template


def choice(source):
    return parse_template(source).children[0]


class ParserTests(unittest.TestCase):
    def assert_parse_error(self, source, code, **kwargs):
        with self.assertRaises(ParseError) as caught:
            parse_template(source, **kwargs)
        self.assertEqual(caught.exception.code, code)
        return caught.exception

    def test_par001_literal(self):
        self.assertEqual(parse_template("Hello world"), Sequence((Literal("Hello world", Span(0, 11)),), Span(0, 11)))

    def test_par002_inline(self):
        node = choice("{red|blue}")
        self.assertIsInstance(node, Choice)
        self.assertEqual([a.body.children[0].text for a in node.alternatives], ["red", "blue"])
        self.assertEqual([a.weight for a in node.alternatives], [Decimal(1), Decimal(1)])

    def test_par003_reference(self):
        self.assertEqual(choice("__color__"), WildcardReference("color", Span(0, 9)))

    def test_par004_hierarchical_reference(self):
        self.assertEqual(choice("__hair/color__").name, "hair/color")

    def test_par005_nested(self):
        node = choice("{red|{blue|green}}")
        nested = node.alternatives[1].body.children[0]
        self.assertIsInstance(nested, Choice)
        self.assertEqual([a.body.children[0].text for a in nested.alternatives], ["blue", "green"])

    def test_par006_weights(self):
        node = choice("{3::red|1::blue}")
        self.assertEqual([a.weight for a in node.alternatives], [Decimal(3), Decimal(1)])
        self.assertEqual([a.body.children[0].text for a in node.alternatives], ["red", "blue"])

    def test_par007_empty_alternative(self):
        self.assertEqual(choice("{hat|}").alternatives[1].body.children, ())
        self.assertEqual(choice("{|hat}").alternatives[0].body.children, ())

    def test_par008_escape(self):
        self.assertEqual(choice(r"\{text\}").text, "{text}")

    def test_par009_unclosed_choice(self):
        self.assert_parse_error("{red|blue", "UNCLOSED_CHOICE")

    def test_par010_unclosed_reference(self):
        self.assert_parse_error("__color", "UNCLOSED_REFERENCE")

    def test_par011_unicode(self):
        source = "銀色の髪 — café 🐺"
        self.assertEqual(choice(source).text, source)
        self.assertEqual(choice("__髪/色__").name, "髪/色")

    def test_par012_multiline(self):
        source = "First line\r\n\nSecond line\t"
        self.assertEqual(choice(source).text, source)

    def test_par013_depth_limit(self):
        source = "{" * 65 + "red|blue" + "}" * 65
        self.assert_parse_error(source, "DEPTH_LIMIT")
        parse_template("{" * 64 + "x" + "}" * 64)
        parse_template("{" * 128 + "x" + "}" * 128, max_depth=128)

    def test_par014_negative_weight(self):
        self.assert_parse_error("{-1::red|blue}", "NEGATIVE_WEIGHT")

    def test_par015_empty(self):
        self.assertEqual(parse_template(""), Sequence((), Span(0, 0)))

    def test_mixed_ast_and_spans(self):
        source = "A {young|old} woman with __hair/color__."
        tree = parse_template(source)
        self.assertEqual([type(c) for c in tree.children], [Literal, Choice, Literal, WildcardReference, Literal])
        self.assertEqual(tree.span, Span(0, len(source)))
        for child in tree.children:
            self.assertTrue(source[child.span.start:child.span.end])
        self.assertEqual(source[tree.children[3].span.start:tree.children[3].span.end], "__hair/color__")

    def test_weighted_nested_and_reference(self):
        node = choice("{2.50::{red|blue} __color__|.5::green}")
        self.assertEqual(node.alternatives[0].weight, Decimal("2.50"))
        self.assertEqual(node.alternatives[1].weight, Decimal(".5"))
        self.assertEqual([type(c) for c in node.alternatives[0].body.children], [Choice, Literal, WildcardReference])

    def test_zero_weight_is_allowed_but_not_all_zero(self):
        self.assertEqual(choice("{0::red|blue}").alternatives[0].weight, Decimal(0))
        self.assert_parse_error("{0::red|0::blue}", "ZERO_TOTAL_WEIGHT")

    def test_invalid_weights(self):
        for token in ("nan", "inf", "1e3", "1.2.3", "oops", "", "9" * 65):
            with self.subTest(token=token):
                self.assert_parse_error("{" + token + "::red|blue}", "INVALID_WEIGHT")

    def test_escape_pipe_and_weight(self):
        node = choice(r"{red\|blue|2\::green}")
        self.assertEqual([a.body.children[0].text for a in node.alternatives], ["red|blue", "2::green"])
        self.assertEqual(node.alternatives[1].weight, Decimal(1))

    def test_escape_reference_and_backslash(self):
        self.assertEqual(choice(r"\__color\__ \\ \q").text, r"__color__ \ \q")
        self.assertEqual(choice("a\\").text, "a\\")

    def test_pipe_outside_choice_is_literal(self):
        self.assertEqual(choice("A | B").text, "A | B")

    def test_reference_invalid_paths(self):
        for name in ("", "/hair", "hair/", "hair//color", "../hair", "hair/..", "C:/hair", " hair", "hair ", "hair\\color", "a\nb", "a|b"):
            with self.subTest(name=name):
                self.assert_parse_error("__" + name + "__", "INVALID_REFERENCE")

    def test_unsupported_future_syntax(self):
        self.assert_parse_error("__hair/*__", "UNSUPPORTED_GLOB")
        self.assert_parse_error("{2$$red|blue}", "UNSUPPORTED_MULTI_SELECT")
        self.assert_parse_error("{1-2$$red|blue}", "UNSUPPORTED_MULTI_SELECT")
        self.assert_parse_error("{{operative.name}}", "UNSUPPORTED_BINDING")
        self.assertIsInstance(choice("{{red|blue}|green}"), Choice)

    def test_diagnostic_location(self):
        error = self.assert_parse_error("line one\n  {red|blue", "UNCLOSED_CHOICE")
        self.assertEqual((error.offset, error.line, error.column), (11, 2, 3))
        self.assertIn("2:3", str(error))
        self.assert_parse_error("text }", "UNEXPECTED_CLOSE")

    def test_length_limit_and_type(self):
        self.assert_parse_error("abc", "TEMPLATE_TOO_LONG", max_length=2)
        parse_template("abc", max_length=3)
        with self.assertRaises(TypeError):
            parse_template(None)
        for depth in (0, 129, True):
            with self.subTest(depth=depth), self.assertRaises(ValueError):
                parse_template("x", max_depth=depth)

    def test_repeat_and_rng_isolation(self):
        state = random.getstate()
        source = "{a|b} __color__ {a|b}"
        self.assertEqual(parse_template(source), parse_template(source))
        self.assertEqual(random.getstate(), state)

    def test_whitespace_preserved(self):
        node = choice("{  red  | 2:: blue |\n green}")
        self.assertEqual([a.body.children[0].text for a in node.alternatives], ["  red  ", " blue ", "\n green"])

    def test_large_whitespace_and_literal(self):
        source = "{" + " " * 100_000 + "red|blue}"
        self.assertEqual(len(choice(source).alternatives[0].body.children[0].text), 100_003)
        self.assertEqual(len(choice("a" * 100_000).text), 100_000)

    def test_singleton_and_empty_group(self):
        self.assertEqual(len(choice("{red}").alternatives), 1)
        self.assertEqual(choice("{}").alternatives[0].body.children, ())


if __name__ == "__main__":
    unittest.main()
