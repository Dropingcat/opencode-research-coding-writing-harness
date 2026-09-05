# Deterministic runtime и orchestration

## 1. Назначение

Runtime переводит состояние графа в ограниченные операции. Он не рассуждает вместо domain и не хранит state в prompt.

## 2. Компоненты

| Компонент | Ответственность |
|---|---|
| `RunController` | lifecycle run и фазы |
| `Planner` | proposals операций из snapshot/gaps |
| `Scheduler` | dependencies, concurrency, leases, attempts |
| `BudgetManager` | reserve/consume/release |
| `StopController` | typed stop reason |
| `ContextBuilder` | узкий versioned context |
| `PromptRenderer` | template + structured blocks |
| `PolicyEngine` | transitions, tool gates, writer eligibility |
| Registries | validators, adapters, skills, hooks |

## 3. Run phases

```text
CREATED
-> INGEST
-> EXTRACT
-> VALIDATE
-> RESEARCH
-> STABILIZE
-> SNAPSHOT
-> WRITE
-> AUDIT
-> COMPLETED | PARTIAL | BLOCKED | FAILED | CANCELLED
```

Фаза — coarse projection; точное состояние живёт в operations/events.

## 4. ResearchOperation

Operation содержит objective, target/gap refs, input snapshot, executor capability, budgets, timeout, retry policy, expected output schema и stop conditions. Logical operation имеет несколько attempts, но один id.

## 5. Planner

Planner сначала использует deterministic policies. LLM MAY предложить query или decomposition, но Scheduler исполняет только admitted operation.

Priority default:

```text
impact * block_severity * resolvability * expected_information_gain / expected_cost
```

Все factors сохраняются. Tie-breaker детерминирован: severity, oldest gap, stable ID.

## 6. Scheduler

- bounded worker pool;
- dependency check;
- lease с expiry;
- cancellation token;
- per-adapter concurrency limit;
- operation deadline;
- typed attempts;
- no unbounded queue growth.

На первом этапе достаточно polling SQLite outbox.

## 7. Budgets

Перед исполнением делается reservation. Учитываются wall time, LLM tokens/cost, queries, fetched docs, tool calls, tribunal rounds и graph expansion. Exhaustion приводит к `PARTIAL`, не к ложному success.

## 8. StopController

Причины: acceptance met, saturation, budget exhausted, deadline, no actionable gaps, external block, policy stop, user cancel, fatal error.

Saturation вычисляется по окну операций: нет нового admitted evidence, revisions и заметного уменьшения weighted gap score.

## 9. ContextBuilder

Context recipe задаёт selectors, depth/node/token limits, redaction и ordering. Context manifest хранит IDs/revisions и hash. Полная история run не передаётся по умолчанию.

## 10. LLM contour

```text
Operation
-> ContextBuilder
-> PromptRenderer
-> ModelGateway
-> JSON schema validation
-> semantic validation
-> ProposalBatch
-> ClaimRegistry
```

Один schema repair attempt допустим. После повторного schema failure операция завершается typed error.

## 11. Recovery

При restart controller читает последнюю committed state, outbox и leases. Истёкшие RUNNING attempts переводятся в recoverable failure либо повторяются по retry policy. Внешний side effect без подтверждения не повторяется автоматически.

## 12. CLI first

Первый интерфейс:

```text
researcher run --input fixture.md --config config.yaml
researcher status RUN_...
researcher resume RUN_...
researcher inspect claim CLM_...
researcher validate --snapshot SNP_...
researcher rebuild --run RUN_...
```

API/UI добавляются после стабилизации application services.

