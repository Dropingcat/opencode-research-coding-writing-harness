# Persistence, события и транзакции

## 1. Модель хранения

На первом этапе используется одна SQLite-база на workspace или run group. В ней сосуществуют materialized state, event log, idempotency records и outbox. Большие документы и source content хранятся отдельными immutable artifacts с hash.

## 2. Почему не чистый event sourcing

Event log нужен для provenance и rebuild, но чтение графа должно быть простым. Поэтому используются:

- append-only события;
- нормализованные materialized tables;
- snapshot metadata;
- reducer/projector tests.

Event log не отменяет обычные таблицы и индексы.

## 3. Минимальные таблицы

```text
runs
questions
claims
quantities
sources
evidence
edges
derivations
gaps
conflicts
events
idempotency_records
outbox
snapshots
schema_migrations
```

Для extensible metadata разрешён JSON, но ключевые query fields MUST быть отдельными колонками.

## 4. UnitOfWork

```python
class UnitOfWork(Protocol):
    def __enter__(self) -> "UnitOfWork": ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
```

Одна domain command выполняется в одной транзакции. В ней атомарно записываются:

1. materialized mutations;
2. events;
3. idempotency outcome;
4. outbox messages.

## 5. Optimistic concurrency

Каждая mutable row имеет revision. Update использует условие `WHERE id=? AND revision=?`. Ноль изменённых строк означает `REVISION_CONFLICT`. Handler не перечитывает и не повторяет mutation молча.

## 6. GraphTransaction

Transaction строит dependency graph proposals. Для `DEPENDENCY_CLOSED_PARTIAL` accepted component обязан содержать все новые endpoints и required relations. Нельзя принять edge к отклонённому temp ref.

Результат:

```python
class CommitResult(BaseModel):
    transaction_id: str
    accepted_ids: list[str]
    rejected: list[RejectedItem]
    event_ids: list[str]
    new_revisions: dict[str, int]
    replayed: bool
```

## 7. Idempotency

Таблица хранит `idempotency_key`, request hash, serialized outcome и expiry policy. Повтор с тем же hash возвращает outcome с `replayed=true`. Другой hash под тем же ключом — hard conflict.

## 8. Outbox polling

Один локальный worker выбирает ready records небольшими пачками, ставит lease и публикует operation в Scheduler. После успеха отмечает delivered. При падении lease истекает. Никакого внешнего broker на R0–R7.

## 9. Snapshot

Snapshot содержит event offset, entity revisions, config/policy/schema hashes, open gaps/conflicts и stop reason. Он immutable и создаётся только после commit. Writer всегда получает snapshot id.

## 10. Dirty propagation

Изменение evidence/source/scope/derivation создаёт `DEPENDENCY_DIRTY` events. Projector помечает downstream nodes `STALE` по ограниченному traversal. Traversal имеет max nodes/depth; превышение создаёт отдельный high-severity Gap, а не бесконечный обход.

## 11. Миграции базы

- Sequential integer version.
- Один `.sql` файл на migration и при необходимости Python data migration.
- Migration выполняется до запуска runtime под exclusive lock.
- Backup/checkpoint создаётся перед data migration.
- Каждая запись изменения данных аудируется: entity, field, before, after, reason, migration version.
- В конце сохраняется статистика processed/changed/skipped/failed.
- Downgrade не обещается автоматически; rollback выполняется восстановлением backup или forward fix.

## 12. Repository rules

- Только infrastructure знает SQL.
- Repository возвращает domain entities или read models, не raw rows.
- Query API ограничен спецификациями, а не строковым SQL от caller.
- N+1 обходы графа запрещаются integration/performance test.
- Foreign keys включаются на каждом connection.
- WAL checkpoint и backup описаны в runbook.

## 13. Crash tests

Обязательные точки инъекции падения:

1. после state write до event append;
2. после event append до outbox;
3. после commit до ответа caller;
4. после lease operation;
5. после внешнего read перед result commit.

Ожидание: либо rollback, либо idempotent replay; повреждённого промежуточного состояния нет.

