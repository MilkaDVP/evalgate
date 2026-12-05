import json
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from evalgate.core import InputError, Result, compare, exact_p, load
from evalgate.render import html


def result(case, correct, category="one", expected="42", answer=None):
    return Result(case, category, correct, answer, expected)


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.baseline = {key: result(key, value) for key, value in [("b", True), ("a", False), ("c", True)]}
        self.candidate = {key: result(key, value) for key, value in [("c", True), ("b", False), ("a", True)]}

    def test_equal_average_can_hide_a_regression(self):
        output = compare(self.baseline, self.candidate, Fraction(0), Fraction(30))
        self.assertEqual(output["overall"]["delta_pp"], 0)
        self.assertEqual(output["gate"]["status"], "BLOCK")
        self.assertEqual([row["case_id"] for row in output["changes"]], ["a", "b"])

    def test_exact_limit_is_inclusive(self):
        output = compare(self.baseline, self.candidate, Fraction(0), Fraction(100, 3))
        self.assertEqual(output["gate"]["status"], "PASS")
        self.assertEqual(output["overall"], output["categories"]["one"])

    def test_missing_extra_and_mismatched_labels_are_errors(self):
        for candidate, description in [
            ({"b": self.candidate["b"], "c": self.candidate["c"]}, "missing"),
            ({**self.candidate, "d": result("d", False)}, "unexpected"),
            ({**self.candidate, "c": result("c", True, "other")}, "categories differ"),
            ({**self.candidate, "c": result("c", True, expected="not 42")}, "expected answers differ"),
        ]:
            with self.subTest(description=description), self.assertRaisesRegex(InputError, description):
                compare(self.baseline, candidate, Fraction(2), Fraction(15))

    def test_exact_mcnemar(self):
        self.assertEqual(exact_p(0, 0), 1.0)
        self.assertEqual(exact_p(5, 0), 0.0625)
        self.assertEqual(exact_p(0, 5), 0.0625)

    def test_html_escapes_values_from_inputs(self):
        candidate = {**self.candidate, "a": result("a", True, answer="<img src=x onerror=alert(1)>")}
        output = compare(self.baseline, candidate, Fraction(2), Fraction(15))
        output["provenance"] = {"run_url": "javascript:alert(1)"}
        report = html(output)
        self.assertIn("&lt;img", report)
        self.assertNotIn("<img", report)
        self.assertNotIn('href="javascript:', report)

    def test_perfect_agreement(self):
        output = compare(self.baseline, self.baseline, Fraction(0), Fraction(0))
        self.assertEqual(output["gate"]["status"], "PASS")
        self.assertEqual(output["changes"], [])
        self.assertEqual(output["overall"]["stable_passes"], 2)
        self.assertEqual(output["overall"]["stable_failures"], 1)


class LoaderTests(unittest.TestCase):
    def test_actionable_line_numbers(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scores.jsonl"
            sample = {"case_id": "id", "category": "group", "correct": True}
            path.write_text(json.dumps(sample) + "\n" + json.dumps(sample) + "\n")
            with self.assertRaisesRegex(InputError, r":2: duplicate case_id"):
                load(path)
            path.write_text(json.dumps({**sample, "correct": 1}) + "\n")
            with self.assertRaisesRegex(InputError, r":1: correct must be a JSON boolean"):
                load(path)
            path.write_text("{bad json\n")
            with self.assertRaisesRegex(InputError, r":1: invalid JSON"):
                load(path)
            path.write_text("\n")
            with self.assertRaisesRegex(InputError, "no scored cases"):
                load(path)
