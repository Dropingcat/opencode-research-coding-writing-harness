"""Tests for L5 Audit Layer (scripts/eanchor_audit.py)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from eanchor_orchestrator import AnchorTrace, run_pipeline  # noqa: E402
from eanchor_route import RouteDecision  # noqa: E402
from eanchor_weight import WeightMatrix  # noqa: E402
from eanchor_audit import AuditReport, audit  # noqa: E402


_MINIMAL_CONCEPT: dict = {
    "concept_id": "test_audit",
    "name": "AuditTest",
    "purpose": "spec_variant",
    "claim_text": "Test claim for L5 audit validation",
    "source_ref": "claim:test_audit",
    "project_context": {},
    "boundaries": ["scope boundary A"],
    "defined_terms": ["term1", "term2"],
    "assumptions": [{"label": "assumption1", "evidence": "proof"}],
    "overlap_score": 0.3,
    "overkill_depth": 1,
}


class TestAuditRejectRequiresEscalation(unittest.TestCase):
    """REJECT with low confidence → AuditReport with verdict set, integrity in [0,1]."""

    def test_audit_reject_requires_escalation(self):
        # Build a trace with REJECT verdict and low confidence
        matrix = WeightMatrix(
            concept_id="test_reject",
            heuristics={
                "E14": {"weight": 0.9, "verdict": "OVERKILL", "sources_cited": 1, "blind_spots": []},
                "E15": {"weight": 0.5, "verdict": "UNCERTAIN", "sources_cited": 0, "blind_spots": ["no explicit boundaries"]},
            },
            branches={"A_taxonomy": 0.35, "B_architecture": 0.4, "C_research": 0.5},
            verdict="REJECT",
            confidence=0.3,
        )
        decision = RouteDecision(
            verdict="REJECT",
            rationale="Concept rejected due to low branch weights",
            blockers=["[E15] no explicit boundaries"],
        )
        trace = AnchorTrace(
            mode="full",
            trace_id="trace:test_reject_001",
            matrix=matrix,
            decision=decision,
        )

        report = audit(trace)

        self.assertIsInstance(report, AuditReport)
        self.assertEqual(report.verdict, "REJECT")
        self.assertAlmostEqual(report.confidence, 0.3)
        self.assertGreaterEqual(report.integrity_score, 0.0)
        self.assertLessEqual(report.integrity_score, 1.0)
        self.assertTrue(report.requires_escalation)


class TestAuditNeverCrashes(unittest.TestCase):
    """deep mode trace → 0.0 ≤ integrity_score ≤ 1.0."""

    def test_audit_never_crashes(self):
        trace = run_pipeline(_MINIMAL_CONCEPT, mode="deep")
        report = audit(trace)

        self.assertIsInstance(report, AuditReport)
        self.assertGreaterEqual(report.integrity_score, 0.0)
        self.assertLessEqual(report.integrity_score, 1.0)


if __name__ == "__main__":
    unittest.main()