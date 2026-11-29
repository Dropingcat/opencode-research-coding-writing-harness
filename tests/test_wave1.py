"""Tests for Wave 1: block_router + handlers + auto_claim fixes."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from block_router import classify_block, classify_blocks
from handlers.numeric_handler import extract_numeric
from handlers.variable_handler import extract_variables, is_metric
from auto_claim import AdaptiveCriteria, detect_feedback_in_text


class TestClassifyBlock(unittest.TestCase):
    def test_verdict_type(self):
        self.assertEqual(classify_block("REJECT (A=0.30, B=0.25)"), "verdict")
        self.assertEqual(classify_block("ADOPT"), "verdict")

    def test_variable_type(self):
        self.assertEqual(classify_block("project_scale=10"), "variable")
        self.assertEqual(classify_block("confidence: 0.85"), "variable")

    def test_unknown_empty(self):
        self.assertEqual(classify_block(""), "unknown")
        self.assertEqual(classify_block("   "), "unknown")

    def test_classify_blocks_multiple(self):
        text = "REJECT (A=0.30)\nproject_scale=10"
        blocks = classify_blocks(text)
        types = [b[1] for b in blocks]
        self.assertIn("verdict", types)
        self.assertIn("variable", types)


class TestNumericHandler(unittest.TestCase):
    def test_extract_tests(self):
        res = extract_numeric("51 tests pass, 3 assertions")
        types = [r["subtype"] for r in res]
        self.assertIn("test_count", types)
        for r in res:
            self.assertEqual(r["type"], "data")

    def test_extract_empty(self):
        self.assertEqual(extract_numeric(""), [])
        self.assertEqual(extract_numeric("nothing here"), [])


class TestVariableHandler(unittest.TestCase):
    def test_extract_known(self):
        res = extract_variables("project_scale=10")
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["key"], "project_scale")
        self.assertEqual(res[0]["value"], 10)

    def test_filter_empty_key(self):
        res = extract_variables("=10")
        self.assertEqual(len(res), 0)

    def test_metric_detection(self):
        self.assertTrue(is_metric("integrity_score"))
        self.assertFalse(is_metric("project_scale"))


class TestFeedbackDetection(unittest.TestCase):
    def test_no_false_match_on_substring(self):
        q, p = detect_feedback_in_text("byudzhet proekta")
        self.assertIsNone(q)


class TestAdaptiveCriteria(unittest.TestCase):
    def test_false_positive_lowers_max_blockers(self):
        c = AdaptiveCriteria()
        c.apply_feedback("false_positive")
        self.assertEqual(c.max_blockers_for_defer, 1)

    def test_true_positive_restores_max_blockers(self):
        c = AdaptiveCriteria()
        c.apply_feedback("false_positive")
        c.apply_feedback("true_positive")
        self.assertEqual(c.max_blockers_for_defer, 2)

    def test_criteria_defaults(self):
        c = AdaptiveCriteria()
        self.assertEqual(c.min_confidence_for_defer, 0.5)
        self.assertEqual(c.max_blockers_for_defer, 2)


if __name__ == "__main__":
    unittest.main()