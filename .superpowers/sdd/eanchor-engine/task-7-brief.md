# Task 7: L5 Audit Layer

**Files:**
- Create: `scripts/eanchor_audit.py`
- Create: `tests/test_anchor_audit.py`

**Depends on:** Task 5 — consumes `AnchorTrace`

## Interfaces

### eanchor_audit.py — L5 Audit Layer

```python
AUDIT_TRIGGERS = {"REJECT": ..., "DEFER": ..., "ADAPT": ...}

@dataclass
class AuditReport:
    trace_id: str
    verdict: str
    confidence: float
    requires_escalation: bool
    integrity_score: float
    gaps: list[str]

def audit(trace: AnchorTrace) -> AuditReport
    """Check integrity of the E-Anchor trace.
    
    Rules:
    - confidence < threshold → gap
    - heuristics with 0 sources → gap
    - heuristics with blind_spots → gap
    - integrity_score = confidence * 0.6 + (1 - len(gaps)*0.1) * 0.4
    - requires_escalation = (require_tribunal AND confidence < 0.5) OR len(gaps) >= 3
    """
```

## Exact tests

### test_anchor_audit.py (2 tests)
- `test_audit_reject_requires_escalation` — REJECT with low confidence → AuditReport with verdict set, integrity in [0,1]
- `test_audit_never_crashes` — deep mode trace → 0.0 ≤ integrity_score ≤ 1.0

## Global Constraints
- stdlib-only
- fail-open
- TDD