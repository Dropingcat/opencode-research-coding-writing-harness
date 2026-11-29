# Task 1 Report: L0 Trigger Detector + L1 Heuristic Runner

**Status:** DONE

## What I Implemented

### `scripts/eanchor_trigger.py` — L0 Trigger Detector
- `ConceptCandidate` dataclass with fields: `concept_id`, `name`, `source_ref`, `purpose`, `claim_text`, `project_context`
- `detect_spec_variant(claim_text, claim_props)` — returns `ConceptCandidate` when:
  - `purpose == "spec_variant"`
  - claim_text is non-empty non-None
  - No `is_active` or `is_duplicate` flags in props
  - Otherwise returns `None` (fail-open)
- `check_duplicate(candidate, existing_concepts)` — case-insensitive match against existing names

### `scripts/eanchor_heuristic.py` — L1 Heuristic Runner
- `HeuristicResult` dataclass: `heuristic_id`, `verdict`, `weight`, `sources_cited`, `blind_spots`, `claim_ids`, `raw_output`
- `HeuristicBundle` dataclass: `concept_id`, `verdicts`, `confidence`, `blind_spots`
- **HEURISTIC_REGISTRY**: 7 callables E14–E20 with deterministic logic based on concept dict fields
  - E14: Overkill check (claim_text length)
  - E15: Unbounded scope (boundaries list)
  - E16: Ambiguous terminology (defined_terms)
  - E17: Unvalidated assumptions (assumptions list + evidence)
  - E18: Redundant claim (overlap_score)
  - E19: Deep overkill drill-down (overkill_depth)
  - E20: Synthesis (always UNCERTAIN)
- **PHASE_1**: `["E14", "E16", "E17", "E18"]` (4 heuristics)
- **PHASE_2**: `{"E14": "E19"}` (conditional — runs only if E14=OVERKILL)
- **PHASE_3**: `["E20"]` (synthesis)
- `execute_heuristic(heuristic_id, concept)` — calls registry function, fallback weight=0.5 on error
- `run_heuristics(concept)` — 3-phase pipeline, computes confidence as average weight, deduplicates blind spots

### `tests/test_anchor_trigger.py` — 7 tests
- 4 required (detects_spec_variant, rejects_non_spec_variant, rejects_empty_text, duplicate_check)
- 3 bonus (rejects_none_text, duplicate_not_found, empty_existing)

### `tests/test_anchor_heuristic.py` — 9 tests
- 4 required (registry_has_all_heuristics, phase_structure, fallback_on_factory_error, heuristic_bundle_confidence)
- 5 bonus (registry_values_are_callable, phase2_structure, verdict_is_expected_string, bundle_blind_spots_is_list, bundle_has_concept_id)

## TDD Evidence

### RED Phase (before implementation)
```
ERROR collecting tests/test_anchor_trigger.py
ModuleNotFoundError: No module named 'eanchor_trigger'
ERROR collecting tests/test_anchor_heuristic.py
ModuleNotFoundError: No module named 'eanchor_heuristic'
```

### GREEN Phase (after implementation)
```
16 passed, 14 subtests passed in 0.13s
```

## Files Changed
| File | Action |
|------|--------|
| `scripts/eanchor_trigger.py` | Created (102 lines) |
| `scripts/eanchor_heuristic.py` | Created (265 lines) |
| `tests/test_anchor_trigger.py` | Created (69 lines) |
| `tests/test_anchor_heuristic.py` | Created (97 lines) |

## Self-Review Findings

1. **stdlib-only**: No external dependencies — only `sys`, `uuid`, `dataclasses`, `typing`. ✅
2. **Fail-open**: Every public function has a `try/except` with `sys.stderr` logging. ✅
3. **Weights in [0.0, 1.0]**: All heuristic weights and fallback weight (0.5) are valid. ✅
4. **Case-insensitive duplicate check**: Uses `.lower()` normalization. ✅
5. **Phase 2 conditional**: E19 only runs when E14 verdict is "OVERKILL". ✅
6. **Confidence computation**: Average of all verdict weights. ✅
7. **Phase 3 (E20) always runs**: After Phase 1 and Phase 2, independent of outcomes. ✅
8. **Dataclass definitions**: Match the brief exactly (`HeuristicResult`, `HeuristicBundle`, `ConceptCandidate`). ✅
9. **`HEURISTIC_REGISTRY` values are callable**: Each entry is a function reference. ✅
10. **Unused code**: Removed `_get_verdict_weight` helper before final commit. ✅

## Concerns
- None. All tests pass, all constraints satisfied.

## Commit
`bfff5e2` — Task 1: L0 Trigger Detector + L1 Heuristic Runner

---

## Fix Report (review finding)

**Finding:** `test_fallback_on_factory_error` did not actually test the error/fallback path — it called a valid heuristic with valid input.

**Changes made:**

| File | Change |
|------|--------|
| `scripts/eanchor_heuristic.py` | Unknown heuristic fallback now returns `verdict="UNSUPPORTED"` with `weight=0.0` (was `"UNCERTAIN"` / `0.5`) |
| `tests/test_anchor_heuristic.py` | Renamed `test_fallback_on_factory_error` → `test_fallback_and_unknown_heuristic`. Added subcase: `execute_heuristic("E99", ...)` → `verdict="UNSUPPORTED"`, `weight=0.0`, `len(blind_spots)>0`. Also added `"UNSUPPORTED"` to the verdict-enum test. |

**Tests run:** `python -m pytest tests/test_anchor_heuristic.py tests/test_anchor_trigger.py -v`  
**Result:** 16/16 passed, 14 subtests passed in 0.10s

**Commit:** `6b6f24e` — fix(task1): add fallback test for unknown heuristic