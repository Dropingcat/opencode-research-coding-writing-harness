# Task 2: L2 Weight Matrix Builder

**Files:**
- Create: `scripts/eanchor_weight.py`
- Create: `tests/test_anchor_weight.py`

**Depends on:** Task 1 — consumes `HeuristicBundle` (verdicts dict with HeuristicResult objects)

## Interfaces

### eanchor_weight.py — L2 Weight Matrix

```python
WEIGHT_MATRIX_SCHEMA — dict with JSON Schema for validation

@dataclass
class WeightMatrix:
    schema_version: str = "1.0"
    concept_id: str = ""
    heuristics: dict[str, dict] — {E14: {weight, verdict, sources_cited, blind_spots}, ...}
    branches: dict[str, float] — {"A_taxonomy": float, "B_architecture": float, "C_research": float}
    verdict: str  — "ADOPT" | "ADAPT" | "DEFER" | "REJECT" | "PENDING"
    confidence: float  — 0.0..1.0

def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float
    """Clamp value to [lo, hi], log warning if out of range."""

def compute_weights(bundle: HeuristicBundle) -> WeightMatrix
    """Branch A = avg(E14*0.7 + E19*0.3)
       Branch B = avg(E15*0.6 + E18*0.4)
       Branch C = avg(E16*0.3 + E17*0.3 + 0.4)
       Verdict: A>0.7→ADOPT, A=0.4-0.7∧B>0.5→ADAPT, A<0.4∧B<0.5→REJECT, else→DEFER
    """

def validate_matrix(matrix: WeightMatrix) -> list[str]
    """Returns list of validation error strings (empty = valid)."""
```

## Exact tests

### test_anchor_weight.py (5 tests)
- `test_adopt_verdict` — branch_A=0.9 > 0.7 → verdict ADOPT
- `test_reject_verdict` — branch_A=0.2, branch_B=0.3 → verdict REJECT
- `test_clamp_out_of_range` — clamp(1.5)==1.0, clamp(-0.5)==0.0, clamp(0.5)==0.5
- `test_validate_valid` — valid matrix → [] errors
- `test_validate_invalid` — invalid verdict + out-of-range branch → ≥2 errors

## Global Constraints
- stdlib-only
- All weights ∈ [0.0, 1.0]
- fail-open
- TDD