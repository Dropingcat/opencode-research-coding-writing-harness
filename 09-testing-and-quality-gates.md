# Тестирование и quality gates

## 1. Цель

Тесты доказывают инварианты и восстановимость, а не только happy path. LLM variability изолируется от deterministic core.

## 2. Пирамида

### Unit

IDs, normalization, state machines, reason codes, scope comparison, quantity arithmetic, priority и budget.

### Property-based

Idempotency, monotonic revisions, graph closure, cycle rejection, serialization round-trip, dirty propagation.

### Contract

Repositories, adapters, plugins, tools, ModelGateway и schemas.

### Integration

SQLite transaction, outbox, controller slice, recovery, legacy subprocess adapter.

### Rivulet

Canonical graph/status/reason codes на synthetic и malina fixtures.

### Feedback-Prediction Loop (44 теста)

3 test suites, 0.18s:

| Suite | Файл | Тестов | Что проверяет |
|-------|------|--------|---------------|
| Unit | `tests/test_feedback_prediction.py` | 12 | Markov, PredictionVector, guard PII, LCS |
| Integration | `tests/test_integration_checkpoint.py` | 13 | CheckpointRunner + TraceAuditor + SQLite |
| Rivulet | `tests/test_rivulet_feedback_prediction.py` | 19 | Regression: metrics, markov, vector, policy thresholds |

### End-to-end

Один offline vertical slice; затем один controlled online slice.

## 3. Deterministic tests

Clock, IDs и random подменяются. Порядок результатов canonical. Tests не зависят от локальной timezone, cwd, сети и provider availability.

## 4. LLM evals

LLM tests не требуют дословного текста. Проверяются schema validity, proposal recall/precision на размеченных fragments, atomic split, evidence span binding и отсутствие prohibited actions. Raw outputs сохраняются для сравнения по model/prompt version.

## 5. Golden fixture policy

Golden нельзя перезаписывать одной командой без diff review. Изменение ожидаемого graph требует reason и, при изменении semantics, ADR/changelog.

## 6. CI stages

```text
format/lint
-> typecheck
-> unit/property
-> contract
-> SQLite integration
-> offline golden
-> package/build
```

Online/provider tests запускаются отдельно и не блокируют обычный локальный цикл из-за внешней нестабильности; release gate может требовать их последний успешный controlled run.

## 7. Coverage

Не устанавливать общий процент как самоцель. 100% branch coverage обязательно для state machines, transaction closure, permission gates и retry classification. Для adapters важнее contract/failure coverage.

## 8. Mutation/failure tests

Критические rules SHOULD проходить mutation testing. Crash injection обязателен для transaction/outbox/recovery.

## 9. Performance guards

Фиксируются upper bounds для traversal nodes, fixture runtime, DB queries на типовой operation и artifact size. Performance regression не оптимизируется заранее, но обнаруживается.

## 10. Release gates

Release запрещён при:

- failing invariant/property test;
- незадокументированной migration;
- schema incompatibility без adapter;
- новом прямом state write;
- missing timeout у внешнего I/O;
- writer invented claim в golden audit;
- невозможности rebuild snapshot;
- unresolved critical security finding.

