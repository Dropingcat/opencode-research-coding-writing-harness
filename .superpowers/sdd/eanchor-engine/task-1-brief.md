# Task 1: L0 Trigger Detector + L1 Heuristic Runner

**Files:**
- Create: `scripts/eanchor_trigger.py` — L0 trigger detector
- Create: `scripts/eanchor_heuristic.py` — L1 heuristic runner
- Create: `tests/test_anchor_trigger.py`
- Create: `tests/test_anchor_heuristic.py`
- Modify: no — hook integration comes in Task 6

## Interfaces

### eanchor_trigger.py — L0 Trigger Detector

```python
@dataclass
class ConceptCandidate:
    concept_id: str
    name: str
    source_ref: str | None
    purpose: str
    claim_text: str
    project_context: dict[str, Any]

def detect_spec_variant(claim_text: str, claim_props: dict) -> ConceptCandidate | None
    """Detect a spec_variant claim.
    Returns None if:
    - purpose != "spec_variant"
    - claim_text is empty/None
    - the concept is active/duplicate
    """

def check_duplicate(candidate: ConceptCandidate, existing_concepts: list[str]) -> bool
    """True if candidate.name (case-insensitive) is in existing_concepts."""
```

### eanchor_heuristic.py — L1 Heuristic Runner

```python
HEURISTIC_REGISTRY = {"E14": ..., "E15": ..., "E16": ..., "E17": ..., "E18": ..., "E19": ..., "E20": ...}
PHASE_1 = ["E14", "E16", "E17", "E18"]
PHASE_2 = {"E14": "E19"}  # if E14=OVERKILL -> E19; else E15
PHASE_3 = ["E20"]

@dataclass
class HeuristicResult:
    heuristic_id: str
    verdict: str       # OVERKILL | NOT_OVERKILL | UNCERTAIN
    weight: float      # 0.0..1.0
    sources_cited: int
    blind_spots: list[str]
    claim_ids: list[str]
    raw_output: dict

@dataclass
class HeuristicBundle:
    concept_id: str
    verdicts: dict[str, HeuristicResult]
    confidence: float
    blind_spots: list[str]

def execute_heuristic(heuristic_id: str, concept: dict) -> HeuristicResult
    """Execute one heuristic via factory_execute_skill subprocess.
    Fallback: weight * 0.5 on error.
    """

def run_heuristics(concept: dict) -> HeuristicBundle
    """Run full pipeline: Phase 1 parallel -> Phase 2 sequential -> Phase 3 synthesis."""
```

## Exact tests

### test_anchor_trigger.py (4 tests)
- `test_detects_spec_variant` — purpose="spec_variant" → ConceptCandidate with name="OTel"
- `test_rejects_non_spec_variant` — purpose="architecture" → None
- `test_rejects_empty_text` — claim_text="" → None
- `test_duplicate_check` — "OTel" in ["otel", "PXI"] → True; in ["PXI"] → False

### test_anchor_heuristic.py (4 tests)
- `test_registry_has_all_heuristics` — all 7 E14-E20 in HEURISTIC_REGISTRY
- `test_phase_structure` — PHASE_1 has 4, E20 in PHASE_3
- `test_fallback_on_factory_error` — execute_heuristic returns HeuristicResult with weight ∈ [0,1] even when factory fails
- `test_heuristic_bundle_confidence` — run_heuristics returns bundle with confidence∈[0,1] and ≥5 verdicts

## Global Constraints
- stdlib-only modules (no pip installs)
- fail-open: errors are caught, logged to stderr, never crash
- All weights ∈ [0.0, 1.0]
- TDD: write tests first, run to confirm failure, implement, run to confirm pass