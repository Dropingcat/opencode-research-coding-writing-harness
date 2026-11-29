# Task 3: L3 Route Decider

**Files:**
- Create: `scripts/eanchor_route.py`
- Create: `tests/test_anchor_route.py`

**Depends on:** Task 2 — consumes `WeightMatrix` (branches dict, heuristics dict, verdict string)

## Interfaces

### eanchor_route.py — L3 Route Decider

```python
@dataclass
class RouteDecision:
    verdict: str       # ADOPT | ADAPT | DEFER | REJECT
    rationale: str     # human-readable with claim references
    next_steps: list[str]
    blockers: list[str]
    adapt_strategy: str | None

def decide_route(matrix: WeightMatrix) -> RouteDecision
    """Based on matrix.verdict and branch weights:

    ADOPT: rationale includes branch values and confidence
    ADAPT: determine strategy from E15/E16/E17/E18 verdicts (FITS/CONFLICT/PARTIAL)
    REJECT: collect blockers from heuristic blind_spots
    DEFER: check which heuristics lack sources, form condition string
    """
```

## Exact tests

### test_anchor_route.py (4 tests)
- `test_adopt_rationale` — ADOPT verdict, "0.85" in rationale, ≥1 next_step
- `test_adapt_strategy` — ADAPT verdict, adapt_strategy=="CONFLICT", "adapter" in next_steps
- `test_reject_blockers` — REJECT verdict, ≥1 blocker
- `test_defer_condition` — DEFER verdict, "Нет источников" in rationale

## Global Constraints
- stdlib-only
- fail-open
- TDD