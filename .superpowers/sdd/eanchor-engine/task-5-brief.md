# Task 5: L0-L5 Orchestrator (main entry point)

**Files:**
- Create: `scripts/eanchor_orchestrator.py`
- Create: `tests/test_anchor_orchestrator.py`

**Depends on:** Tasks 1-4 (imports from all modules)

## Interfaces

### eanchor_orchestrator.py — CLI entry point

```python
MODES = {"fast": 3, "full": 4, "deep": 5, "recheck": 3}

@dataclass
class AnchorTrace:
    mode: str
    concept: ConceptCandidate
    bundle: HeuristicBundle | None
    matrix: WeightMatrix | None
    decision: RouteDecision | None
    integration: IntegrationEvent | None
    trace_id: str

def run_pipeline(concept_dict: dict, mode: str = "full") -> AnchorTrace
    """Run E-Anchor pipeline.
    L0: Create ConceptCandidate
    L1: run_heuristics()
    L2: compute_weights() [skip for fast/recheck]
    L3: decide_route()
    L4: integrate() [skip for fast]
    L5: check escalate [only deep]
    """

def main(argv: list[str] | None = None) -> int
    """--concept, --claim-id, --mode, --json, --claim-text CLI args."""
```

## Exact tests

### test_anchor_orchestrator.py (4 tests)
- `test_full_pipeline_produces_verdict` — full mode → trace_id, matrix, decision all set
- `test_fast_mode_skips_l2` — fast mode → decision exists, integration is None
- `test_deep_mode_does_not_crash` — deep mode → decision exists
- `test_all_modes_work` — all 4 modes produce valid traces

## Global Constraints
- stdlib-only
- fail-open
- argparse CLI
- --json flag for JSON output