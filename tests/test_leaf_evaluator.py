"""Калибровка: самосогласованность на эталонах (валидация способ 1)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from static_leaf_evaluator import LeafEvaluator  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "leaf_samples.py"


class TestLeafEvaluator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evals = LeafEvaluator().evaluate_file(FIXTURE)
        cls.by_name = {e.qualname: e for e in cls.evals}

    def codes(self, name):
        return {f["code"] for f in self.by_name[name].findings}

    def test_clean_is_high(self):
        ev = self.by_name["clean_typed"]
        self.assertEqual(ev.blocker, 0)
        self.assertGreaterEqual(ev.score, 0.95)
        self.assertEqual(ev.findings, [])

    def test_bare_except_is_critical(self):
        ev = self.by_name["bad_untyped"]
        self.assertIn("C2", self.codes("bad_untyped"))
        self.assertIn("C4", self.codes("bad_untyped"))
        self.assertIn("B1", self.codes("bad_untyped"))
        self.assertEqual(ev.blocker, 3)
        self.assertLess(ev.score, 0.15)

    def test_broad_silent_is_major(self):
        ev = self.by_name["broad_silent"]
        self.assertIn("C3", self.codes("broad_silent"))
        self.assertIn("C4", self.codes("broad_silent"))
        self.assertEqual(ev.blocker, 2)

    def test_broad_logged_not_flagged_as_silent(self):
        self.assertNotIn("C3", self.codes("broad_logged"))
        self.assertNotIn("C4", self.codes("broad_logged"))

    def test_narrow_return_none_is_not_swallow(self):
        self.assertFalse({"C3", "C4"} & self.codes("narrow_return_none"))

    def test_waiver_with_reason_downgrades_but_keeps_record(self):
        ev = self.by_name["waived_silent"]
        self.assertNotIn("C4", self.codes("waived_silent"))
        self.assertIn("C4", {w["code"] for w in ev.waived})
        self.assertTrue(all(w["waiver_reason"] for w in ev.waived))
        self.assertLess(ev.blocker, 2)

    def test_waiver_without_reason_rejected(self):
        ev = self.by_name["waiver_without_reason"]
        self.assertIn("C4", self.codes("waiver_without_reason"))
        self.assertTrue(any("без reason" in e for e in ev.waiver_errors))

    def test_env_waived_inline(self):
        self.assertNotIn("B3", self.codes("env_injection"))

    def test_any_detected_in_annotations_only(self):
        self.assertIn("A2", self.codes("any_typed"))

    def test_no_double_count_of_nested(self):
        outer = self.by_name["outer"]
        inner = self.by_name["outer.<locals>.inner"]
        self.assertNotIn("C2", {f["code"] for f in outer.findings})
        self.assertIn("C2", {f["code"] for f in inner.findings})
        self.assertLess(outer.n_nodes, 12)

    def test_determinism(self):
        again = LeafEvaluator().evaluate_file(FIXTURE)
        self.assertEqual([e.to_dict() for e in self.evals],
                         [e.to_dict() for e in again])

    def test_weights_validation(self):
        with self.assertRaises(ValueError):
            LeafEvaluator({"sig": 0.5, "wire": 0.5, "block": 0.5})

    def test_parse_error_is_critical_not_silent(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "broken.py"
            bad.write_text("def (:\n", encoding="utf-8")
            ev = LeafEvaluator().evaluate_file(bad)[0]
            self.assertEqual(ev.blocker, 3)
            self.assertEqual(ev.score, 0.0)

    def test_module_side_effects(self):
        ev = self.by_name.get("<module>")
        if ev:
            self.assertGreater(len(ev.findings), 0)

    def test_zero_args_allow_self(self):
        """self/cls без аннотации не должны давать A1."""
        ev = self.by_name.get("__init__") or self.by_name.get("method")
        if ev:
            codes = self.codes(ev.qualname)
            self.assertNotIn("A1", codes)


if __name__ == "__main__":
    unittest.main(verbosity=2)