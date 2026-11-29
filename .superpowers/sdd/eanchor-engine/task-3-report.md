# Task 3 Report: L3 Route Decider

## Status

**DONE** — all requirements met, all 4 tests passing.

## Files

| File | Action | Lines |
|------|--------|-------|
| `scripts/eanchor_route.py` | Created | ~174 |
| `tests/test_anchor_route.py` | Created | ~124 |

## Commits

```
facb3bc feat(t3): L3 Route Decider
```

## Test Summary

| Test | Result | Notes |
|------|--------|-------|
| `test_adopt_rationale` | PASS | ADOPT verdict, "0.85" in rationale, ≥1 next_step |
| `test_adapt_strategy` | PASS | ADAPT verdict, adapt_strategy=="CONFLICT", "adapter" in next_steps |
| `test_reject_blockers` | PASS | REJECT verdict, ≥1 blocker from heuristic blind_spots |
| `test_defer_condition` | PASS | DEFER verdict, "Нет источников" in rationale |

## Implementation

- **`RouteDecision`** dataclass with `verdict`, `rationale`, `next_steps`, `blockers`, `adapt_strategy`
- **`decide_route(matrix)`** branches by `matrix.verdict`:
  - **ADOPT** — rationale includes branch key=value pairs and confidence
  - **ADAPT** — calls `_deduce_adapt_strategy()` checking E15–E18 verdicts for CONFLICT/FITS/PARTIAL
  - **REJECT** — calls `_collect_blockers()` gathering all heuristic `blind_spots` prefixed by `[HID]`
  - **DEFER** — calls `_collect_unsourced_heuristics()` flagging IDs with `sources_cited==0` as `"Нет источников у E14, E15"`
  - **PENDING/unknown** — fallback fall-through rationale, empty next_steps

## Concerns

None. Implementation is stdlib-only, fail-open (`.get()` defaults, all verdicts covered including fallback).

## Report Path

`.superpowers/sdd/eanchor-engine/task-3-report.md`