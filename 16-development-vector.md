# 16. Вектор развития (diagnosis + работающий план)

Дата: 2026-09-06. Автор: аудит researcher-core (360 тестов OK, CLI-прогоны).

## 1. Диагноз: где мы относительно декларации

Проект сделал толстое детерминированное ядро R0–R3 и **остановился у входа в вертикальные этапы R4–R8**. Flat verdict-pipeline так и не вытеснен; ядро не вызывается реальным входом (фикстуро-движок).

### Отклонения от плана (факт vs декларация)

| Декларация | Факт |
|---|---|
| Этап A странджера + `HermesLegacyAdapter` (ADR-007, backlog №13) | ❌ не начат; legacy из `run_research.sh` не обёрнут |
| Первая миграционная цель: raw_report → claim-parser **адаптер** → ProposalBatch (02 §8) | ⚠️ сделано, но через **rule-based капсулы**, не через LLM-агентов (отклонение в плюс, требует легализации) |
| R4 Planner/Scheduler/ResearchQueue/gaps-driven targeted research | ❌ нет (есть только TokenMeter) |
| R6 stop/recovery, checkpoint/resume | ⚠️ budget есть, recovery нет |
| R7 Writer + WriterContext + post-write audit | ⚠️ WriterContext в схеме артефакта; логики нет |
| R8 opencode/legacy интеграция | ❌ нет |
| ADR-007 (legacy только через ACL) | ⚠️ нарушено в `guard.py`: зашит `E:\...\doc_guard\src` + fallback |
| ADR-009 (policy — единственный источник эвристик) | ✅ частично |

## 2. Вектор: сохранить глубину детерминизма, но закрыть вертикаль

Постулат: **ядро не фикстуро-движок.** Сначала сделать его вызываемым реальным исследованием, потом углублять адаптеры.

### P1 — Странджер: ядро становится вызываемым (этап A/B)
- Реализовать `HermesLegacyAdapter`: CLI-контракт поверх `research-orchestrator` + legacy scripts
  (input schema, output schema, timeout, max output, audit, disable behavior). Обернуть subprocess-цепочку.
- Цель: `research-orchestrator` продолжает работать, но атомарно через runtime (не «код без адресата»).
- Закрывает WS-16 HARNESS: запитать HARNESS research-контур от `researcher_core`
  (units/uncertainty/formulas + CLI), а не от 13 потерянных скриптов.

### P2 — Легализация + фикс guard
- Признать rule-based экстракторы **reference extraction** (одна очевидная реализация; ADR).
  НЕ возвращать LLM-claim-parser как обязательный.
- Вынести `doc_guard` из кода в config/env (порт) — убрать Windows-path и fallback-риск.

### P3 — R4 slices (малый)
- `ResearchQueue` + `GapBuilder/ConflictBuilder`-driven **targeted operation** (Resolve A17,
  а не «ищи малину») — главное отличие графа от flat pipeline; ~90% готово в r3_validators.

### P4 — Чистота
- Обновить `malina_research_service_fixture.yaml` до схемы 0.2 (artifact-check → зелёный).
- Причесать `runtime.py`: убрать дубли-адаптеры, задекларировать `rebuild_state_from_events`.

### Стоп-лист (не делать сейчас)
R5 академические providers, MCP-адаптеры, R6 checkpoint — пока ResearcherQueue не получит реальный вход.

## 3. Статус слоёв (зеркало)

| Слой | Статус |
|---|---|
| R0 ядро (event-sourcing, sqlite, идемпотентность) | ✅ зрелое, покрыто тестами |
| R1 entities (граф знаний) | ✅ реализован, валидируется |
| R3 validators | ✅ 769 LOC, тесты |
| numeric / uncertainty / formulas | ✅ deterministic |
| guard | ⚠️ с fallback-инаком; вынести в env |
| offline_pipeline | ✅ smoke-путь |
| R4 ResearchQueue / targeted | ⏳ каркас (следующий шаг P3) |
| MCP-интеграция / real LLM-цикл | ⏳ порты есть, адаптеров нет — стоп |
| R7 Writer | ⏳ только схема |
| R8 opencode/legacy интеграция | ⏳ P1 |

## 4. Критерий «ядро работает»

1. `research-orchestrator` доводит документ до `WriterContext` через runtime (адаптеры + graph), без ручного ведения flat pipeline.
2. `GapBuilder`/`ConflictBuilder` порождают **targeted ResearchOperations** (не общие поиски).
3. `artifact-check malina_research_service_fixture.yaml` — зелёный (0 high).
4. HARNESS research-контур импортирует `researcher_core` (units/uncertainty/formulas) без потерянных скриптов.