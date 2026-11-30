# E-Anchor Engine Integration Guide

**Version:** 1.0.0 — merged to master 2026-11-29

## What it is

E-Anchor Engine — эвристический движок якорей для автоматической оценки новых концептов в процессе разработки. 5 уровней глубины, 7 эвристик (E14-E20), граф весов ветвей A/B/C, и маршрутизация ADOPT/ADAPT/DEFER/REJECT.

## Architecture

```
spec_variant claim ──→ L0 Trigger ──→ L1 Heuristics ──→ L2 Weight Matrix ──→ L3 Route ──→ L4 Integration ──→ L5 Audit
                          │                 │                  │                  │              │              │
                     detect_spec_     E14-E20        compute_weights()    decide_route()   integrate()    audit()
                     variant()        via factory
```

## File map

| File | Layer | Purpose |
|---|---|---|
| `scripts/eanchor_trigger.py` | L0 | Detects `spec_variant` claims via DOM |
| `scripts/eanchor_heuristic.py` | L1 | Runs E14-E20 heuristics (deterministic + factory) |
| `scripts/eanchor_weight.py` | L2 | Computes branch weights A/B/C, validates schema |
| `scripts/eanchor_route.py` | L3 | Decides ADOPT/ADAPT/DEFER/REJECT |
| `scripts/eanchor_integrate.py` | L4 | Creates plan items, archives claims |
| `scripts/eanchor_orchestrator.py` | L0-L5 | CLI entry point, all modes |
| `scripts/eanchor_audit.py` | L5 | Integrity scoring, escalation check |
| `eanchor_runner.SKILL.md` | — | Factory skill registration |

## Weight Matrix formulas

```
Branch A (Taxonomy)   = avg(E14*0.7 + E19*0.3)
Branch B (Architecture) = avg(E15*0.6 + E18*0.4)
Branch C (Research)   = avg(E16*0.3 + E17*0.3 + 0.4)

Verdict:
  A > 0.7                          → ADOPT
  0.4 ≤ A ≤ 0.7 AND B > 0.5       → ADAPT
  A < 0.4 AND B < 0.5              → REJECT
  else                             → DEFER
```

## Modes

| Mode | Layers | Use case |
|---|---|---|
| `fast` | L0→L1→L3 | Known concept, cached weights |
| `full` | L0→L1→L2→L3→L4 | New concept, first time |
| `deep` | L0→L1→L2→L3→L4→L5 | Controversial / blocker |
| `recheck` | L0→L1→L2→L3 | Repeat for deferred concepts |

## CLI usage

```bash
# Full pipeline (JSON output)
python scripts/eanchor_orchestrator.py --concept "ConceptName" --mode full --json

# Deep mode with audit
python scripts/eanchor_orchestrator.py --concept "RiskyConcept" --mode deep --json

# Fast mode (skip weight matrix)
python scripts/eanchor_orchestrator.py --concept "KnownConcept" --mode fast

# Custom fields
python scripts/eanchor_orchestrator.py --concept "X" --claim-id "c_001" --claim-text "Description" --mode full --json
```

## Hook integration

The `plan_check_hook.py` in `opencode-dom-memory-plugin/opencode/hooks/` includes an automatic E-Anchor trigger:

1. On every user prompt, queries DOM for `purpose='spec_variant'` claims
2. For each new concept, runs `full` mode pipeline
3. Prints result as `[DOM project memory] E-Anchor [trace_id] concept: FULL -> VERDICT`
4. Fail-open: never blocks the hook

## Tests (51 total)

```bash
python -m pytest tests/test_anchor_trigger.py tests/test_anchor_heuristic.py tests/test_anchor_weight.py tests/test_anchor_route.py tests/test_anchor_integrate.py tests/test_anchor_orchestrator.py tests/test_anchor_audit.py -v
```

## Deployment

Scripts are deployed to both:
- `cosmic-eagle/scripts/` (development)
- `opencode-dom-memory-plugin/scripts/` (production — for hook runtime access)

## Lite-profile limitations

DOM runs in `lite` profile on this project: `simulated=true`, `admitted_independent=0`. All E-Anchor claims are `review_level=self`. Transition to `strict` profile required for production chain-of-custody.

## Spec

Full spec: `docs/e-anchor-engine-spec.md`
Implementation plan: `docs/superpowers/plans/2026-11-29-eanchor-engine.md`