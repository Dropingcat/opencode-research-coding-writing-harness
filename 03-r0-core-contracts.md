# R0: доменное ядро и контракты

## 1. Цель R0

R0 создаёт скучный, полностью offline фундамент. В нём нет LLM, поиска, plugins, async scheduler и writer. Результат R0 — возможность безопасно принять типизированную команду, проверить инварианты, атомарно записать state и восстановить его.

## 2. Пакеты R0

```text
domain/ids.py
domain/enums.py
domain/value_objects.py
domain/entities.py
domain/commands.py
domain/events.py
domain/state_machines.py
application/claim_registry.py
application/transactions.py
ports/repositories.py
infrastructure/sqlite/
```

## 3. IDs

```python
@dataclass(frozen=True, slots=True)
class EntityId:
    value: str

    @classmethod
    def new(cls, prefix: str, clock: Clock, random: RandomSource) -> "EntityId": ...
```

Формат: `<PREFIX>_<ULID>`. Prefix: `RUN`, `QST`, `CLP`, `CLM`, `QTY`, `SRC`, `EVD`, `EDG`, `DRV`, `GAP`, `CNF`, `EVT`, `TXN`, `SNP`, `OPR`.

LLM temp refs не являются EntityId и разрешаются внутри одной ProposalBatch.

## 4. Минимальные enums

```python
class ClaimStatus(StrEnum):
    OPEN = "open"
    SUPPORTED = "supported"
    PARTIALLY_SUPPORTED = "partially_supported"
    CONTRADICTED = "contradicted"
    REJECTED = "rejected"
    STALE = "stale"
    SUPERSEDED = "superseded"

class AdmissionStatus(StrEnum):
    CANDIDATE = "candidate"
    ADMITTED = "admitted"
    REJECTED = "rejected"
    NEEDS_REVIEW = "needs_review"

class ValidationOutcome(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    WARN = "warn"
    UNKNOWN = "unknown"

class CommitPolicy(StrEnum):
    ALL_OR_NOTHING = "all_or_nothing"
    DEPENDENCY_CLOSED_PARTIAL = "dependency_closed_partial"
```

Значения enum — стабильный wire API. Переименование требует schema migration.

## 5. Общая метаинформация

```python
class EntityMeta(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    schema_version: str
    revision: int = Field(ge=1)
    run_id: str
    created_at: datetime
    created_by: ActorRef
```

UTC и timezone-aware обязательны. Serializer нормализует datetime в RFC 3339.

## 6. Proposal и authoritative entity

```python
class ClaimProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    temp_id: str
    proposition: str = Field(min_length=1)
    proposed_type: str
    proposed_scope: dict[str, object]
    source_span_ref: str | None = None
    extraction_run_id: str

class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    meta: EntityMeta
    proposition: str
    normalized_proposition: str
    claim_type: str
    scope_id: str
    status: ClaimStatus = ClaimStatus.OPEN
```

Нельзя создавать `Claim` вызовом constructor из adapter. Factory является внутренней частью `ClaimRegistry`.

## 7. Command envelope

```python
class CommandEnvelope(BaseModel):
    command_id: str
    command_type: str
    run_id: str
    actor: ActorRef
    idempotency_key: str
    expected_revisions: dict[str, int]
    causation_id: str | None
    correlation_id: str
    payload: dict[str, object]
```

Command handler MUST быть детерминирован относительно state, clock/random abstractions и payload.

## 8. Event envelope

```python
class EventEnvelope(BaseModel):
    event_id: str
    event_type: str
    aggregate_id: str
    aggregate_revision: int
    run_id: str
    actor: ActorRef
    timestamp: datetime
    causation_id: str
    correlation_id: str
    schema_version: str
    payload: dict[str, object]
```

Минимальные события: `RUN_CREATED`, `QUESTION_CREATED`, `PROPOSAL_RECEIVED`, `CLAIM_ADMITTED`, `CLAIM_REJECTED`, `EDGE_ADMITTED`, `VALIDATION_RECORDED`, `CLAIM_STATUS_CHANGED`, `SNAPSHOT_CREATED`.

## 9. ClaimRegistry

```python
class ClaimRegistry:
    def __init__(
        self,
        graph: GraphRepository,
        events: EventStore,
        validators: ValidatorRegistry,
        unit_of_work: UnitOfWork,
        clock: Clock,
        ids: IdFactory,
    ): ...

    def execute(self, command: CommandEnvelope) -> CommandResult: ...
    def admit(self, batch: ProposalBatch, policy: CommitPolicy) -> AdmissionResult: ...
```

Registry выполняет orchestration domain mutation, но не SQL. Все writes проходят UnitOfWork.

## 10. State transition

```python
class TransitionRequest(BaseModel):
    target_id: str
    expected_revision: int
    requested_status: str
    reason_codes: list[str]
    evidence_refs: list[str]
```

State machine возвращает events либо typed rejection. Прямое присваивание `claim.status = ...` запрещено.

## 11. Canonical JSON

- UTF-8, без BOM;
- keys сортируются при hash/signature;
- `Decimal` сериализуется строкой;
- enum — строковым value;
- неизвестные поля запрещены на command boundary;
- `null` отличается от отсутствующего поля только если schema это описывает;
- hash вычисляется по canonical bytes.

## 12. R0 dry-run fixture

Вход содержит один claim о росте показателя и quantity `12 %`. Dry run должен:

1. создать run/question;
2. принять ProposalBatch;
3. создать claim и quantity;
4. записать события и state одной транзакцией;
5. создать snapshot;
6. повторить тот же command;
7. доказать отсутствие новых entities/events;
8. rebuild projection из event log и сравнить canonical JSON.

## 13. R0 Definition of Done

- 100% state transitions покрыты unit tests;
- property tests проверяют idempotency и revision monotonicity;
- SQLite integration test переживает искусственный rollback;
- domain не импортирует infrastructure;
- `ruff` и type checker проходят;
- public schemas сохранены как fixtures;
- нет сети, subprocess и model SDK.

