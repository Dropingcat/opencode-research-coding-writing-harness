# E-Anchor Engine Integration Guide

**Version:** 1.1.0 — merged to master 2026-11-29, Wave 1 wired 2026-11-30

## What it is

E-Anchor Engine — эвристический движок якорей для автоматической оценки новых концептов в процессе разработки. 5 уровней глубины, 7 эвристик (E14-E20), граф весов ветвей A/B/C, и маршрутизация ADOPT/ADAPT/DEFER/REJECT.

**Wave 1 (2026-11-30):** block router + data handlers + feedback loop. 93 теста. E22 audit полностью применён (3 Critical + 4 Important исправлено).

## Architecture

```
spec_variant claim ──→ L0 Trigger ──→ Classify Block ──→ L1 Heuristics ──→ L2 Weight Matrix ──→ L3 Route ──→ L4 Integration ──→ L5 Audit
                           │               │                  │                  │              │              │                    │
                      detect_spec_    6 типов:             E14-E20        compute_weights()    decide_route()   integrate()    audit()     feedback_loop()
                      variant()       numeric/variable/…
```

**Нововведения Wave 1:**

```
Block text → block_router.py
                   ├── numeric/variable ──→ handlers/ (skip L1-L3) ──→ claim (type=data)
                   ├── decision/concept/verdict ──→ L0-L5 (existing)
                   └── feedback ──→ auto_claim.feedback_loop() ──→ AdaptiveCriteria (L4, not L5)
```

## File map (Wave 1)

| File | Layer | Purpose |
|---|---|---|
| `scripts/eanchor_trigger.py` | L0 | Detects `spec_variant` claims via DOM |
| `scripts/block_router.py` | L0 | Classifies 6 block types (verdict/numeric/variable/decision/concept/feedback) |
| `scripts/handlers/numeric_handler.py` | L0.1 | Extracts number+unit → type=data |
| `scripts/handlers/variable_handler.py` | L0.1 | Extracts key=value pairs |
| `scripts/eanchor_heuristic.py` | L1 | E14-E20, YAML-backed + factory |
| `scripts/heuristic_executor.py` | L1 | YAML-backed executor (reads config/heuristics.yaml) |
| `scripts/eanchor_weight.py` | L2 | Weight matrix A/B/C, JSON Schema |
| `scripts/eanchor_route.py` | L3 | ADOPT/ADAPT/DEFER/REJECT |
| `scripts/eanchor_integrate.py` | L4 | Plan items, archival |
| `scripts/eanchor_orchestrator.py` | L0-L5 | CLI, `--mode fast/full/deep/recheck` |
| `scripts/eanchor_audit.py` | L5 | Deep provenance audit |
| `scripts/auto_claim.py` | L4 | Feedback loop, AdaptiveCriteria |
| `scripts/claim_writer.py` | CLI | DOM claim automation |
| `scripts/tools/adversarial_auditor.py` | tool | 3-level code audit CLI |
| `eanchor_runner.SKILL.md` | — | Factory skill |
| `config/heuristics.yaml` | — | Heuristic contracts (7 heuristics) |

## Claims extracted in session 2026-11-29 (live examples)

Фактические claims записанные в DOM в ходе разработки E-Anchor (branch: main):

| # | Claim ID (8) | Тип | Purpose | Что извлекли |
|---|---|---|---|---|
| 1 | `68d88704` | decision | audit_acceptance | E22 аудит: V1-V5 приняты и исправлены. 1 Critical + 4 Important. bridge_mapper 100% coverage. |
| 2 | `af92d2ee` | concept | architecture | claim_writer.py — CLI автоматизация. 3 режима, 5 шаблонов, --auto. |
| 3 | `9d1c926b` | text | heuristic_trace | E2E live тест PXI: E14=NOT_OVERKILL(0.3), E16=OK(0.4)... verdict=REJECT. |
| 4 | `f5f7984b` | concept | heuristic_contract | E14 Overkill Check: детерминированная проверка. Порог `context_size > project_scale * 10`. |
| 5 | `e91ea07b` | text | heuristic_trace | HeuristicExecutor test run: 74 теста, все эвристики, full pipeline. |

**Паттерн извлечения (de facto):**
```
prompt агента → distillate.capture() → statement
    ↓
statement содержит "E22 audit" / "E-Anchor" / "heuristic" → classify_block() → type
    ↓
auto_claim.trace_to_claim() генерирует {type, purpose, text, keywords}
    ↓
dom_claim(plan_task="П2", …) → DOM ledger
```

**Реальный пример из сессии:**
```
Промпт пользователя:  "смотри ты сейчас рассматриваешь ветку харнесс отличную от дом"
→ distillate.capture → statement
→ classify_block → "feedback" (нет, не так)
→ feedback_loop(quality="false_positive")
→ AdaptiveCriteria.apply_feedback("false_positive")
   → min_confidence_for_defer: 0.50 → 0.60
   → max_blockers_for_defer: 2 → 1

Промпт: "давай гони"
→ quality="true_positive"
→ AdaptiveCriteria.apply_feedback("true_positive")
   → min_confidence_for_defer: 0.60 → 0.55 (restore)
   → max_blockers_for_defer: 1 → 2 (bidirectional, I4 fix)
```

## Weight Matrix formulas

```
Branch A (Taxonomy)   = avg(E14*0.7 + E19*0.3)     [renormalized if missing]
Branch B (Architecture) = avg(E15*0.6 + E18*0.4)
Branch C (Research)   = avg(E16*0.3 + E17*0.3 + 0.4)

Verdict:
  A > 0.7                          → ADOPT
  0.4 ≤ A ≤ 0.7 AND B > 0.5       → ADAPT
  A < 0.4 AND B < 0.5              → REJECT
  else                             → DEFER
```

## E22 audit fixes applied (Wave 1)

| # | Finding | Severity | Fix |
|---|---|---|---|
| V1 | existing_stack computed, not returned → E15 dead | Critical | Added `component` + `existing_stack` to bridge_mapper return |
| V3 | `hash()` non-deterministic (PYTHONHASHSEED) | Important | `hashlib.sha256()` |
| V4 | `bool("False")` is True | Important | Explicit string comparison |
| V5 | overkill_depth double-count | Important | `set()` union |
| V2 | component not passed to E15 | Important | Added `component` field |
| I3 | substring false positives | Important | `re.search(r'\b...\b')` |
| I4 | max_blockers one-way to 0 | Important | Bidirectional: true_positive restores |
| C1 | criteria.json dir doesn't exist | Critical | `os.makedirs(exist_ok=True)` in loader + saver |
| C2 | "skip L1-L3" no code path | Critical | `if block_type in ("numeric","variable"):` skip in orchestrator |
| C3 | feedback in deep-only L5 | Critical | Moved to L4 (runs in full/deep) |
| I1 | concurrent criteria.json writes | Important | Atomic write (temp→rename) |

## Modes

| Mode | Layers | Use case |
|---|---|---|
| `fast` | L0→L1→L3 | Known concept, cached weights |
| `full` | L0→L1→L2→L3→L4 | New concept, first time |
| `deep` | L0→L1→L2→L3→L4→L5 | Controversial / blocker |
| `recheck` | L0→L1→L2→L3 | Repeat for deferred |

## CLI usage

```bash
# Full pipeline (JSON output)
python scripts/eanchor_orchestrator.py --concept "ConceptName" --mode full --json

# Deep mode with audit
python scripts/eanchor_orchestrator.py --concept "RiskyConcept" --mode deep --json

# Fast mode (skip weight matrix)
python scripts/eanchor_orchestrator.py --concept "KnownConcept" --mode fast
```

### Wave 1 additions

```bash
# Block router
python scripts/block_router.py --text "51 tests pass"   # → numeric
python scripts/block_router.py --text "REJECT (A=0.30)"  # → verdict

# Numeric handler
python scripts/handlers/numeric_handler.py --text "80 tests, 3 assertions"

# Variable handler
python scripts/handlers/variable_handler.py --text "project_scale=10 confidence:0.85"

# Adversarial audit
python scripts/tools/adversarial_auditor.py scripts/bridge_mapper.py --level 1 3 --scope logic

# Claim writer
python scripts/claim_writer.py --template audit-acceptance --text "E22 findings" --mcp
```

## Tests (93 total)

```bash
python -m pytest tests/test_anchor_trigger.py tests/test_anchor_heuristic.py tests/test_anchor_weight.py tests/test_anchor_route.py tests/test_anchor_integrate.py tests/test_anchor_orchestrator.py tests/test_anchor_audit.py tests/test_heuristic_executor.py tests/test_wave1.py -v
```

- 80 original tests (unchanged)
- 13 Wave 1 tests (block router 4, numeric 2, variable 3, feedback 1, adaptive criteria 3)

## Deployment

Scripts deployed to both:
- `cosmic-eagle/scripts/` (development)
- `opencode-dom-memory-plugin/scripts/` (production — for hook runtime)

Hook wiring: `opencode-dom-memory-plugin/opencode/hooks/plan_check_hook.py` — block router classification перед spec_variant query, direct-path для numeric/variable, feedback loop на user prompt.

## Lite-profile limitations

DOM runs in `lite` profile: `simulated=true`, `admitted_independent=0`. All E-Anchor claims are `review_level=self`. Transition to `strict` profile required for production chain-of-custody.

## Spec

Full spec: `docs/e-anchor-engine-spec.md`
Implementation plan: `docs/superpowers/plans/2026-11-29-eanchor-engine.md`

## Session claims ledger (2026-11-29)

All claims recorded in DOM branch `main` during E-Anchor development:

```
68d88704  decision  audit_acceptance   E22 findings accepted, V1/V3-V5 fixed
af92d2ee  concept   architecture       claim_writer.py CLI automation
9d1c926b  text      heuristic_trace    PXI E2E test results
f5f7984b  concept   heuristic_contract E14 definition
e91ea07b  text      heuristic_trace    HeuristicExecutor test run (74 tests)
```