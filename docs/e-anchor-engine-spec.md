# E-Anchor Engine: Эвристический движок якорей через DOM-план и роутинг

**Status:** Spec v1  
**Plan revision:** r56 → r57 (extend)  
**Branch:** `IY` (П1.7 — новый план-айтем)  
**Requires:** П1.3 (Proof Map), П1.4 (Factory MCP), П1.6 (SDPA PromptComposer)

---

## 1. What & Why

**Проблема:** 7 эвристик E14-E20 формализованы как вопросы, но не встроены в цикл агента. Агент не имеет:
- Триггеров на появление нового концепта (→ запустить E14)
- Графа весов для автоматического выбора ветви (A/B/C)
- Многоуровневой (3-5+) глубины чеклистов с валидацией на каждом уровне
- Прослеживаемости: «почему E14 = OVERKILL?» → к конкретному клайму в DOM

**Что строим:** E-Anchor Engine — слой между `plan_hook` (который ловит план из plan mode) и `factory_run_queue` (который запускает skills). Он:
1. **Перехватывает** появление новых концептов в плане (`purpose="spec_variant"`)
2. **Запускает** дерево эвристик (ветви A/B/C) через DOM + Factory
3. **Записывает** веса в граф (dom_claim с `purpose="heuristic_weight"`)
4. **Определяет** маршрут: ADOPT | ADAPT | DEFER | REJECT
5. **Фиксирует** всю цепочку: контракт → триггер → эвристики → вердикт → план-айтем

---

## 2. Многоуровневая архитектура (5 уровней)

```
Уровень 0: TRIGGER — появление нового концепта в плане
    ↑↓
Уровень 1: HEURISTIC — запуск E14..E20 через factory_execute_skill("researcher")
    ↑↓
Уровень 2: GRAPH — запись весовой матрицы в DOM (purpose="heuristic_weight")
    ↑↓
Уровень 3: ROUTE — выбор маршрута (ADOPT/ADAPT/DEFER/REJECT) на основе графа
    ↑↓
Уровень 4: INTEGRATE — создание план-айтема, запись в plan_hook, обновление контекста
```

### Уровень 0: Триггер (Trigger)

```yaml
trigger:
  id: E_TRIGGER_00
  событие: plan_hook детектирует claim с purpose="spec_variant"
  поле_проверки: claim.text ИЛИ claim.keywords содержит новый концепт
  действие: создать объект ConceptCandidate в контексте фабрики
  анти-спам: если тот же концепт уже в работе (status != "resolved"), не дублировать
  глубина: 0 (сигнал, без вычислений)
```

### Уровень 1: Эвристики (Heuristic Layer)

```yaml
layer:
  id: E_LAYER_01
  вход: ConceptCandidate (concept_id, name, source_ref, purpose)
  алгоритм:
    фаза_1_параллельно:
      - factory_run_queue(E14_OverkillCheck, concept)
      - factory_run_queue(E16_ProvenanceCheck, concept)
      - factory_run_queue(E17_LandscapeCheck, concept)
      - factory_run_queue(E18_CompetitiveCheck, concept)
    фаза_2_последовательно:
      - если E14 = OVERKILL:
          factory_run_queue(E19_CounterfactualCheck, concept)
      - иначе:
          factory_run_queue(E15_IntegrationCheck, concept)
    фаза_3_синтез:
      - factory_run_queue(E20_ContractDrivenSynthesis, {
          concept, e14_verdict, e15_result, e16_result, e17_result, e18_result, e19_result
        })
  выход: HeuristicBundle (verdicts_per_heuristic, confidence, blind_spots)
  глубина: 1
  чеклист:
    [ ] E14: Overkill Check — 5 вопросов
    [ ] E15: Integration Check — 4 вопроса
    [ ] E16: Provenance Check — 3 вопроса
    [ ] E17: Landscape Check — 4 вопроса
    [ ] E18: Competitive Check — 4 вопроса
    [ ] E19: Counterfactual Check — 3 вопроса (только если E14 = OVERKILL)
    [ ] E20: Contract-Driven Synthesis — сводный вердикт
```

### Уровень 2: Граф весов (Graph Weight Layer)

```yaml
layer:
  id: E_LAYER_02
  вход: HeuristicBundle
  алгоритм:
    шаг_1: для каждой эвристики вычислить вес от 0.0 до 1.0
      вес_E14 = overkill_risk: HIGH→0.1, MEDIUM→0.5, LOW→0.9
      вес_E15 = 1 - (conflicts / (touchpoints + 1)) * 0.5 + synergies * 0.1
      вес_E16 = min(1.0, sources_cited / 5)
      вес_E17 = min(1.0, landscape_coverage / 0.7)
      вес_E18 = competitive_edge / 10
      вес_E19 = 1 - abs(counterfactual_applicability)
    шаг_2: агрегировать в 3 ветви
      ветвь_A_таксономия = avg(вес_E14 * 0.7 + вес_E19 * 0.3)  # weighted
      ветвь_B_архитектура = avg(вес_E15 * 0.6 + вес_E18 * 0.4)
      ветвь_C_исследование = avg(вес_E16 * 0.3 + вес_E17 * 0.3 + 0.4)  # E20 влияет
    шаг_3: записать в DOM
      dom_claim(plan_task="П1.7.Y", type="data", purpose="heuristic_weight",
        text="Веса для {concept}",
        columns={e14_weight, e15_weight, ...},
        method="E-Anchor Engine v1")
  выход: WeightMatrix (ветви A/B/C с весами + confidence)
  глубина: 2
  чеклист:
    [ ] Каждый вес ∈ [0.0, 1.0]
    [ ] Вес имеет источник в вердикте эвристики
    [ ] Ветви A/B/C не конфликтуют по триггерам
    [ ] Запись в DOM завершена
```

### Уровень 3: Маршрутизация (Route Layer)

```yaml
layer:
  id: E_LAYER_03
  вход: WeightMatrix
  алгоритм:
    тип_маршрута:
      если ветвь_A > 0.7: ADOPT (принять как есть)
      если ветвь_A 0.4-0.7 И ветвь_B > 0.5: ADAPT (адаптировать)
      если ветвь_A < 0.4 И ветвь_B < 0.5: REJECT (отклонить)
      иначе: DEFER (отложить до новых данных)
    для ADAPT: выбрать стратегию адаптации из эвристик E15/E18
    для DEFER: записать условие для пересмотра (data_gap / new_source)
    для REJECT: записать blocker (claim_id причина)
  выход: RouteDecision (verdict, rationale, next_steps, blockers[])
  глубина: 3
  чеклист:
    [ ] Вердикт ≠ UNKNOWN
    [ ] rationale ссылается на claim_id из Layer 1
    [ ] next_steps валидны для фабрики
    [ ] Если REJECT: blocker записан в DOM
    [ ] Если ADAPT: стратегия адаптации приложена
```

### Уровень 4: Интеграция (Integration Layer)

```yaml
layer:
  id: E_LAYER_04
  вход: RouteDecision
  алгоритм:
    ADOPT: создай план-айтем П1.N+1 с title="{concept}: внедрение"
    ADAPT: создай план-айтем П1.N+1 с title="{concept}: адаптация {стратегия}"
    DEFER: запиши dom_claim(type="text", classification="factual",
           text="{concept}: отложено до {условие}")
    REJECT: запиши dom_annotate(claim_id=concept_claim_id,
            kind="archive", reason="REJECT через E-Anchor: {rationale}")
    универсально:
      - dom_plan_ingest(plan=new_plan_items, mode="partial", base_revision=r56)
      - factory_run_queue(skill="prompt_composer", context={concept, route_decision})
  выход: IntegrationEvent (plan_item_id OR archived_claim, hook_triggered)
  глубина: 4
  чеклист:
    [ ] План-айтем создан/обновлён в DOM
    [ ] Контекст промпта обновлён
    [ ] Агент уведомлён (через plan_hook)
    [ ] Цепочка прослеживаема: trigger → heuristic → graph → route → integrate
```

### Уровень 5: Аудит (Audit Layer) — опционально, для critical/controversial

```yaml
layer:
  id: E_LAYER_05
  триггер: route_decision.verdict = REJECT ИЛИ вес_ветви_А < 0.3 ИЛИ blocker ≠ null
  алгоритм:
    - factory_external_audit()  # запустить tribunal-judge против цепочки
    - dom_trace(branch="IY")  # проверить readiness цепочки
    - если readiness < 0.6: escalation к человеку
  выход: AuditReport (integrity_score, gaps, escalation_required)
  глубина: 5
  чеклист:
    [ ] Tribunal запущен для controversial вердиктов
    [ ] Цепочка клаймов полна (все 7 эвристик покрыты)
    [ ] readiness ≥ 0.6 или эскалация
```

---

## 3. Интеграция с существующим планом (r56 → r57)

Добавляем П1.7 в план:

| ID | Title | Branch | Purpose |
|---|---|---|---|
| П1.7 | E-Anchor Engine | **IY** | Эвристический движок якорей |
| П1.7.1 | Триггер-детектор концептов | IY100 | Перехват spec_variant из plan_hook |
| П1.7.2 | Heuristic Runner (E14-E20) | IY200 | Исполнение эвристик через factory |
| П1.7.3 | Weight Matrix Builder | IY300 | Вычисление весов ветвей A/B/C |
| П1.7.4 | Route Decider | IY400 | Маршрутизация ADOPT/ADAPT/DEFER/REJECT |
| П1.7.5 | Integration Handler | IY500 | Создание план-айтемов и обновление контекста |
| П1.7.6 | Audit Layer (L5) | IY600 | Опциональный аудит для controversial |

Связи с существующими:
- **П1.7.1** ← basis П1.6 (SDPA PromptComposer) — триггер использует его контекст
- **П1.7.2** ← basis П1.4 (Factory MCP) — исполнение через factory_run_queue
- **П1.7.3** ← basis П1.3 (Proof Map) — веса пишутся как data-claims
- **П1.7.4** ← basis П1.5 (DORC Architecture) — route decision = observer-controller

---

## 4. Формальный контракт E-Anchor Engine

```yaml
e_anchor_engine:
  contract_id: "e-anchor-v1"
  version: "1.0"
  вход:
    концепт: string  # название концепта
    проект_контекст:
      stack: list[string]
      constraints: list[string]
      current_vector: string  # "X=-2, Y=-1, Z=-2"
    user_anchors: list[string]  # цитаты/вопросы пользователя
  процесс:
    layers: [trigger, heuristic, graph, route, integrate]
    depth: 5
    max_heuristics_per_run: 7
    parallel_phase_1: [E14, E16, E17, E18]
    sequential_phase_2: [E15|E19, E20]
  выход:
    route_decision:
      verdict: ADOPT | ADAPT | DEFER | REJECT
      rationale: string  # ссылки на claim_id
      next_steps: list[string]
      blockers: list[claim_id]
    weight_matrix:
      ветвь_A: float  # таксономия
      ветвь_B: float  # архитектура
      ветвь_C: float  # исследование
      confidence: float
    integration_event:
      plan_item_id: string | null
      archived_claim_id: string | null
  валидация:
    l1_syntax: все поля заполнены
    l2_logic: verdict ≠ UNKNOWN И confidence > 0
    l3_semantic: каждый blocker ссылается на существующий claim_id
```

---

## 5. Схема роутинга: от действия агента к эвристике

```mermaid
flowchart TD
    A[Агент встречает новый концепт] --> B{plan_hook детектирует\nspec_variant?}
    B -->|Да| C[E-Anchor Trigger L0]
    B -->|Нет| D[Normal flow]

    C --> E{Layer 1: Heuristic}
    E --> E14[E14 Overkill Check]
    E --> E16[E16 Provenance Check]
    E --> E17[E17 Landscape Check]
    E --> E18[E18 Competitive Check]

    E14 --> F{E14 = OVERKILL?}
    F -->|Да| E19[E19 Counterfactual]
    F -->|Нет| E15[E15 Integration]

    E19 & E15 & E16 & E17 & E18 --> G{Layer 2: Graph}
    G --> H[Weight Matrix A/B/C]

    H --> I{Layer 3: Route}
    I -->|A > 0.7| J[ADOPT]
    I -->|A 0.4-0.7 & B > 0.5| K[ADAPT]
    I -->|A < 0.4 & B < 0.5| L[REJECT]
    I -->|else| M[DEFER]

    J & K & L & M --> N{Layer 4: Integrate}
    N --> O[Plan item / Archive / Defer note]
    O --> P{Layer 5: Audit?\ncontroversial?}
    P -->|Да| Q[Tribunal audit]
    P -->|Нет| R[DONE → context updated]
```

---

## 6. JSON-Schema для graph-весов (машинный контракт)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "EAnchorWeightMatrix",
  "type": "object",
  "properties": {
    "schema_version": {"type": "string", "enum": ["1.0"]},
    "concept_id": {"type": "string"},
    "generated_at": {"type": "string", "format": "date-time"},
    "heuristics": {
      "type": "object",
      "properties": {
        "E14": {"$ref": "#/$defs/heuristic_entry"},
        "E15": {"$ref": "#/$defs/heuristic_entry"},
        "E16": {"$ref": "#/$defs/heuristic_entry"},
        "E17": {"$ref": "#/$defs/heuristic_entry"},
        "E18": {"$ref": "#/$defs/heuristic_entry"},
        "E19": {"$ref": "#/$defs/heuristic_entry"},
        "E20": {"$ref": "#/$defs/heuristic_entry"}
      }
    },
    "branches": {
      "type": "object",
      "properties": {
        "A_taxonomy": {"type": "number", "minimum": 0, "maximum": 1},
        "B_architecture": {"type": "number", "minimum": 0, "maximum": 1},
        "C_research": {"type": "number", "minimum": 0, "maximum": 1}
      },
      "required": ["A_taxonomy", "B_architecture", "C_research"]
    },
    "verdict": {
      "type": "string",
      "enum": ["ADOPT", "ADAPT", "DEFER", "REJECT", "PENDING"]
    },
    "confidence": {"type": "number", "minimum": 0, "maximum": 1}
  },
  "required": ["schema_version", "concept_id", "heuristics", "branches", "verdict"],
  "$defs": {
    "heuristic_entry": {
      "type": "object",
      "properties": {
        "weight": {"type": "number", "minimum": 0, "maximum": 1},
        "verdict": {"type": "string"},
        "sources_cited": {"type": "integer", "minimum": 0},
        "blind_spots": {"type": "array", "items": {"type": "string"}},
        "claim_ids": {"type": "array", "items": {"type": "string"}}
      },
      "required": ["weight", "verdict"]
    }
  }
}
```

---

## 7. Связь с существующими компонентами

| Компонент | Роль в E-Anchor | Интеграция |
|---|---|---|
| **plan_hook** | Триггер L0 — детектит spec_variant | Поле `purpose` на claim |
| **Factory MCP** | Исполнение эвристик L1 | `factory_run_queue(skill="researcher", contract={...})` |
| **DOM (claims)** | Хранение весов L2, маршрутов L3, событий L4 | `dom_claim(plan_task=..., type="data", purpose="heuristic_weight")` |
| **Proof Map** | Pre-mortem для L3-L4 решений | `purpose="pre_mortem"` на сложных route |
| **SDPA PromptComposer** | Контекст для L0 триггера | `current_vector` из контекста |
| **DORC Architecture** | Observer-Controller-Plant | E-Anchor = Observer; Route = Controller; Plan = Plant |
| **PolicyEngine** | Валидация L3-L4 | policy gates на verdict |
| **Semantic Router** | Reroute при AMBIGUOUS | fallback на E20 |

---

## 8. Режимы работы

| Режим | Когда | Глубина | Что отключено |
|---|---|---|---|
| `fast` | Известный концепт, кеширован | L0→L1→L3 (пропуск L2) | Weight Matrix (берётся из кеша) |
| `full` | Новый концепт, первый раз | L0→L1→L2→L3→L4 | Ничего |
| `deep` | Controversial / blocker | L0→L1→L2→L3→L4→L5 | Ничего |
| `recheck` | Повторная проверка DEFER | L0→L1(только изменённые)→L2→L3 | Эвристики с unchanged verdict |

---

## 9. Метрики эффективности

| Метрика | Формула | Цель |
|---|---|---|
| **Anchor Coverage** | anchors_covered / total_anchors | ≥ 0.9 |
| **Heuristic Completeness** | heuristics_executed / heuristics_required | 1.0 |
| **Trace Depth** | layers_traversed / 5 | ≥ 0.8 |
| **Verdict Stability** | unchanged_verdicts / total_verdicts (recheck) | ≥ 0.7 |
| **False Positive REJECT** | REJECT where later ADOPT | ≤ 0.1 |
| **Integration Latency** | trigger→integrate wall time | ≤ 30 min |