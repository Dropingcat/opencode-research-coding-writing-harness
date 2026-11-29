# Task 4: L4 Integration Handler

**Files:**
- Create: `scripts/eanchor_integrate.py`
- Create: `tests/test_anchor_integrate.py`

**Depends on:** Task 3 — consumes `RouteDecision`

## Interfaces

### eanchor_integrate.py — L4 Integration Handler

```python
@dataclass
class IntegrationEvent:
    plan_item_id: str | None
    archived_claim_id: str | None
    hook_triggered: bool
    errors: list[str]

def integrate(decision: RouteDecision, concept: dict) -> IntegrationEvent

def integrate_adopt(decision, concept) -> IntegrationEvent
    """ADOPT/ADAPT: return event with plan_item_id, hook_triggered=True"""

def integrate_reject(decision, concept) -> IntegrationEvent
    """REJECT: return event with archived_claim_id"""

def integrate_defer(decision, concept) -> IntegrationEvent
    """DEFER: return event, no plan_item_id, no archive"""

def call_dom_claim(plan_task, type_, text, purpose, **kwargs) -> dict
    """Write claim to DOM (interface — actual MCP call is a subprocess)."""
```

## Exact tests

### test_anchor_integrate.py (2 tests)
- `test_adopt_creates_event` — ADOPT → plan_item_id is not None, hook_triggered=True
- `test_reject_has_archive` — REJECT → archived_claim_id is not None, hook_triggered=False

## Global Constraints
- stdlib-only
- fail-open
- TDD