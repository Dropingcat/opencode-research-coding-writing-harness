# Эксплуатация, наблюдаемость и runbook

## 1. Operating model

Первый runtime — локальный single process с SQLite и artifact directory. Один supervisor MAY перезапускать процесс. Распределённая эксплуатация не требуется.

## 2. Run manifest

Каждый run сохраняет application build, DB schema, contracts, policies, validators, adapters, skills, prompts, model policies, input hashes и budgets. Секреты не сохраняются.

## 3. Структурированные логи

Обязательные поля: timestamp UTC, level, run_id, operation_id, attempt_id, correlation_id, component, event/reason code, duration и outcome. Source spans и prompts не дублируются; используются artifact refs/hash.

## 4. Метрики

- run outcomes/duration;
- operation latency/failure/retry;
- claims by status;
- evidence и numeric provenance coverage;
- weighted gaps/conflicts;
- stale propagation size;
- adapter availability/rate limits;
- token/query/document budgets;
- writer forbidden/invented claim findings;
- outbox age и lease recovery.

## 5. Health

`liveness` означает, что process отвечает. `readiness` проверяет DB migration version, writable workspace, registries и обязательные adapters. Внешний optional provider не делает весь runtime unready.

## 6. Backup

Перед migration и важным run создаётся SQLite online backup и manifest. Artifact directory копируется content-addressed или сохраняется отдельно. Recovery регулярно тестируется, а не только описывается.

## 8. Feedback-Prediction Loop (Wave 1-3, 2026-11-29)

Система runtime-метрик, предсказания шагов и аудита. 0 внешних зависимостей.

### 8.1 Компоненты

| Компонент | Файл | Назначение |
|-----------|------|------------|
| **MetricsObserver** | `src/researcher_core/observability.py` | Port-wrapper: duration/entity_count → SQLite |
| **ActionStitcher** | `src/researcher_core/predictive_planner.py` | Markov chain 6×6 для 6 состояний pipeline |
| **PredictionVector** | `src/researcher_core/prediction_vector.py` | 5-dim вектор (completion, confidence, similarity, anomaly, risk) |
| **CheckpointRunner** | `src/researcher_core/checkpoint_hook.py` | Центральный координатор 4 слоёв |
| **PII guard** | `src/researcher_core/guard.py` | PII-паттерны (email, SSN, phone, card) для untrusted |
| **verify_chain** | `scripts/verify_chain.py` | Верификация hash-цепи EventEnvelope |

### 8.2 Схема данных SQLite

Таблица `metrics` (рядом с `state`, `events`, `outbox`):
```sql
CREATE TABLE IF NOT EXISTS metrics (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    operation TEXT NOT NULL,
    event_type TEXT NOT NULL DEFAULT '',
    duration_ms REAL NOT NULL,
    entity_count INTEGER NOT NULL DEFAULT 0,
    timestamp_ms INTEGER NOT NULL,
    correlation_id TEXT
);
```

Таблица `prediction_cache`:
```sql
CREATE TABLE IF NOT EXISTS prediction_cache (
    key TEXT PRIMARY KEY,
    completion_probability REAL NOT NULL DEFAULT 0,
    next_step_confidence REAL NOT NULL DEFAULT 0,
    trajectory_similarity REAL NOT NULL DEFAULT 0,
    anomaly_score REAL NOT NULL DEFAULT 0,
    risk_score REAL NOT NULL DEFAULT 0,
    updated_at INTEGER NOT NULL
);
```

### 8.3 Интеграция с harness

```python
# runtime.py
checkpoint = CheckpointRunner(db=metrics_db, stitcher=stitcher)
auditor = TraceAuditor(checkpoint_runner=checkpoint)
# Каждый record() вызывает checkpoint.on_event()

# После execute порта:
checkpoint.on_command("CLAIM_ADMITTED", duration_ms=12.3, entity_count=5)
# → SQLite + Markov + PredictionVector + hooks
```

### 8.4 Anti-bias guard

Prediction инжектится в brief агента только если `next_step_confidence >= 0.5`.
При anomaly > 2.0 или risk > 0.7 — ALERT независимо от confidence.

### 8.5 Pipeline состояния Markov

```
init → extract → validate → verify → synthesize → report
```

Seed-матрица (12 переходов) для холодного старта. Обновляется online.

1. Проверить phase, active operations, lease expiry и outbox age.
2. Не менять таблицы вручную.
3. Выполнить `status`/`inspect`.
4. Если lease истёк — `resume` по policy.
5. Если external side effect uncertain — пометить operation `NEEDS_REVIEW`.
6. При invariant violation остановить run и сохранить diagnostic bundle.

## 8. Runbook: повреждённый output adapter

Raw payload помещается в quarantine, фиксируется schema error и adapter version. Graph не меняется. После исправления parser создаётся новая attempt; raw исторический payload сохраняется.

## 9. Runbook: budget exhaustion

Run завершается `PARTIAL`; snapshot содержит открытые high-impact gaps. Writer получает их как ограничения. Бюджет не увеличивается автоматически.

## 10. Runbook: retraction/source change

Создать новую source content revision и validation event, отозвать affected evidence, запустить bounded dirty propagation и revalidation. Старый snapshot не переписывать.

## 11. Диагностический пакет

Включает run manifest, state summary, event range, operation attempts, reason codes, DB integrity report и redacted logs. Credentials, полный private content и unredacted prompts исключаются.

## 12. Ручные вмешательства

Любое ручное решение оформляется command/event с actor, reason и exact target revision. Прямое редактирование SQLite допустимо только как аварийное восстановление копии с отдельным incident report; результат не считается штатным authoritative run.

