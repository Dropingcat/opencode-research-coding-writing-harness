# Plan: Feedback-Prediction Loop (П2.1–П2.5)

> Дата: 2026-11-29
> Всего: ~740 строк, 16 файлов (5 новых, 9 изменённых, 2 untouched)
> Зависимости: 0 внешних

---

## Архитектура (общая)

```
MetricsObserver ──→ ActionStitcher ──→ PredictionVector ──→ brief ──→ agent
     ↓                   ↓                   ↓
  duration_ms         event_type         5-dim vector       80 chars
     ↓                   ↓                   ↓
  z-score ─────────── Markov ────────── risk_score ───── PXI loop
     ↓                   ↓                              ↑
  anomaly_score ────────┴────────────────────────────────┘
     ↓
  Audit Layer ─── guard.py PII ── verify_chain.py ── compliance
```

## Волна 1: База (1–2 дня, ~400 строк)

### 1.1 `src/researcher_core/observability.py` (NEW, +60)
- `MetricsObserver` — port-wrapper декоратор
- `MetricsDB` — SQLite-адаптер (таблица `metrics`)
- 9 точек: TP1–TP9 (CommandHandlerPort, CapsuleRunnerPort, registry.execute и т.д.)

### 1.2 `src/researcher_core/predictive_planner.py` (NEW, +150)
- `ActionStitcher` — Markov chain 1st order, 6 состояний
- `MarkovTransition` — dataclass состояния
- Seed-матрица из тестов (12 переходов)

### 1.3 `src/researcher_core/prediction_vector.py` (NEW, +120)
- `PredictionVector` — 5-компонентный вектор
- `VectorStore` — 3 адаптера (InMemory, SQLite, PlanTree)
- z-score через MetricsObserver.duration_ms
- LCS-сходство с эталонными траекториями

### 1.4 PII-паттерны в guard.py (+4 строки)
- SSN, email, phone, credit card regex
- Только для provenance="untrusted"

### 1.5 `scripts/verify_chain.py` (NEW, +60)
- Верификация hash chain EventEnvelope
- fail-open: report only

### 1.6 `tests/test_predictive_planner.py` (NEW, +80)
- 5 тестов: марков, предсказание, seed, пустая матрица, confidence gate

## Волна 2: Интеграция (3–5 дней, ~200 строк)

### 2.1 `runtime.py` (+10)
- MetricsObserver wiring в `build_sqlite_runtime()`

### 2.2 `harness.py` (+10)
- ActionStitcher hook после `record()`

### 2.3 SKILL.md (+10)
- DYNAMIC STATE секция с prediction injection

### 2.4 `prompt_composer.py` (NEW, +120)
- PXI-цикл: трассировка → адаптация → композиция промпта

### 2.5 `semantic_cache.py` (NEW, +80)
- Кэш по sha256 (request_hash) + Jaccard similarity
- TTL = 25 (из policy)

## Волна 3: Завершение (1 неделя, ~140 строк)

### 3.1 Predictive Planner (+5)
- Confidence gate: < 0.5 → hide from brief

### 3.2 `research_policy.yaml` (+15)
- 3 эвристики: anomaly_z_threshold, cache.ttl, metrics.retention_days

### 3.3 CI `.github/workflows/verify.yml` (+20)
- verify_chain.py как CI-шаг

### 3.4 Rivulet тесты (3 теста)
- metrics + markov + prediction_vector

---

## Критерии готовности

### Волна 1
- [ ] `python -c "from researcher_core.observability import MetricsObserver"` — OK
- [ ] `pytest tests/test_predictive_planner.py` — 5 тестов pass
- [ ] `pytest tests/test_prediction_vector.py` — 4 теста pass
- [ ] `pytest tests/test_guard.py --pii` — 3 теста pass
- [ ] `python scripts/verify_chain.py` на пустом .dom-memory → "chain: OK"

### Волна 2
- [ ] `build_sqlite_runtime()` пишет в metrics table
- [ ] После `record()` → `trajectory.observe()` вызывается
- [ ] brief содержит непустой DYNAMIC STATE
- [ ] `prompt_composer.py` собирает слои
- [ ] semantic cache hit/miss > 0.3

### Волна 3
- [ ] hidden predictions не попадают в brief
- [ ] `verify_chain.py` — часть CI, fail-open
- [ ] prediction accuracy > 0.7 на 10 runs
- [ ] 0 PII bypass