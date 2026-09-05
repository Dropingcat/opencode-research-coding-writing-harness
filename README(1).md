# Researcher Core / Hermes: документация для разработчиков

**Статус:** стартовый комплект  
**Версия:** 0.1  
**Основание:** фактическая архитектура `researcher` и целевая спецификация агентной платформы  
**Главный принцип:** LLM производит предложения и свидетельства; код принимает решения.

## Зачем нужен этот комплект

Документы задают практический путь от текущего `research-orchestrator` к работоспособному `researcher-core`. Это не описание идеального фреймворка и не попытка сразу построить распределённую multi-agent платформу. Приоритеты первого цикла:

1. восстановить исполнимый deterministic runtime;
2. создать сухое доменное ядро без сети и LLM;
3. закрепить claim-level state, события и транзакции;
4. проверить ядро на фиксированных fixtures;
5. только после этого подключать существующих агентов, поиск и legacy scripts.

## Порядок чтения

| Файл | Для чего нужен |
|---|---|
| `01-engineering-principles.md` | обязательные инженерные правила и boring defaults |
| `02-current-to-target-migration.md` | что сохраняем, заменяем и в каком порядке переносим |
| `03-r0-core-contracts.md` | точные границы первого доменного ядра |
| `04-persistence-events-transactions.md` | SQLite, repository, event log, revisions, atomic commit |
| `05-claim-validation-pipeline.md` | жизненный цикл claim, evidence, quantity, gap и conflict |
| `06-runtime-orchestration.md` | controller, planner, scheduler, budgets и stop conditions |
| `07-periphery-adapters-skills-tools.md` | LLM, search, tools, skills, hooks, plugins и legacy |
| `08-development-workflow.md` | ветки, изменения, review, миграции и Definition of Done |
| `09-testing-and-quality-gates.md` | test pyramid, fixtures, CI и release gates |
| `10-operations-and-observability.md` | запуск, восстановление, логи, метрики и runbook |
| `11-roadmap-and-decisions.md` | вертикальные срезы R0–R8 и принятые решения |
| `12-policy-config-and-heuristics.md` | единый versioned policy config для эвристик, лимитов, порогов и stop-условий |
| `13-service-artifact-specification.md` | эталон сервисного snapshot-артефакта: поля, оси состояний, provenance, writer context, function-to-artifact map |
| `14-domain-capability-blocks.md` | единый реестр physics/chemistry/mathematics tools, skills, backend libraries и migration risks после переезда |
| `15-migration-recovery-inventory.md` | журнал найденных компонентов с сервера/GitHub/local dumps, включая разделение research tools и ops infrastructure |
| `docs/r0-simplification-tracker.md` | явный трекер временных R0 упрощений и closure gates |
| `docs/implementation-artifact-alignment.md` | сверка реализованного блока с target YAML artifact и планом движения к capsules |
| `docs/scalable-architecture-seams.md` | ports/protocols слой, чтобы SQLite/MCP/YAML adapters подключались без переписывания domain core |
| `docs/core-chain-status-and-debt-review.md` | checkpoint: реализованная архитектурная цепочка, изменения, плюсы/минусы и активные упрощения |
| `multidomain-researcher-architecture-github-study.md` | target architecture / north star для мультидисциплинарного researcher-а и обзор внешних решений |
| `researcher-core-architecture.md` | базовая архитектура code-first ядра и модульной стыковки блоков |
| `researcher-current-architecture-and-flows.md` | текущее состояние researcher-контура и циклы прохождения информации |
| `templates/component-spec-template.md` | обязательный паспорт нового компонента |
| `templates/adr-template.md` | шаблон архитектурного решения |

## Нормативность

В документах используются:

- **MUST / MUST NOT** — обязательное требование или запрет;
- **SHOULD / SHOULD NOT** — правило по умолчанию; отклонение требует объяснения;
- **MAY** — допустимый вариант.

При конфликте документов приоритет имеет более узкий контракт, если он не нарушает hard invariants из `01-engineering-principles.md`.

## Первый рабочий результат

Первый vertical slice не использует интернет и LLM. Он обязан:

```text
создать ResearchRun и Question
-> принять ClaimProposal + QuantityProposal
-> провести GraphTransaction
-> сохранить события и materialized state в SQLite
-> создать Evidence и relation
-> запустить validators
-> построить Gap и Snapshot
-> повторить команду без дублей
-> восстановить тот же state из event log
```

До прохождения этого сценария запрещено расширять систему новыми search providers, tribunal-ролями и сложными planner-стратегиями.

## Текущий стартовый скелет

Создан минимальный Python package skeleton:

```text
src/researcher_core/
tests/
config/research_policy.yaml
pyproject.toml
```

Первые команды контроля:

```powershell
$env:PYTHONPATH='src'; python -m unittest discover -s tests -v
$env:PYTHONPATH='src'; python -m researcher_core.debt . --json debt-report.json --fail-on none
$env:PYTHONPATH='src'; python -m researcher_core.artifact malina_research_service_fixture.yaml --json artifact-gap-report.json
$env:PYTHONPATH='src'; python -m researcher_core.artifact artifacts/malina_research_service_artifact_target.yaml --fail-on-gap
```

`researcher_core.debt` — ранний debt scanner. Он фиксирует явные debt markers, недореализованные участки и подозрительные числовые литералы в коде. Цель не «ругаться на всё», а не дать временным упрощениям стать невидимым state.

`researcher_core.artifact` — мягкая сверка YAML fixture с целевым
`research-service-artifact/0.2`. Текущие расхождения сохраняются в
`artifact-gap-report.json` и описаны в `docs/artifact-gap-register.md`.

`docs/soft-harness-testing.md` описывает локальный harness/bubble режим, который
используется между дорогими agent-review циклами.

Текущий R0 micro-slice уже покрывает IDs, command/event envelopes, минимальный
in-memory ClaimRegistry dry-run, минимальные
Claim/Quantity proposal/entity contracts, GraphEdge как единственное место для
authoritative links, canonical serialization,
config-backed reason codes, idempotency replay, in-memory UnitOfWork rollback и
event-log projection rebuild, snapshot metadata и YAML artifact gap checks.
Claim status updates теперь проходят через `TransitionRequest`/state-machine, а
не через прямое присваивание.
Добавлен первый capsule/capability contract: капсула возвращает только
observation/proposal и не может заявить authoritative state. Первый offline
`LocalTextClaimExtractionCapsule` извлекает простой процент из локального текста
и передаёт предложения в registry; admission всё равно выполняет core.
`OfflineResearchPipeline` уже связывает локальный документ, source/evidence
observation, claim/quantity proposals, registry admission и target-shape artifact
builder в один dependency-free smoke path.
Добавлен ports/protocols слой и composition root `build_in_memory_runtime()`,
чтобы будущие SQLite/MCP/schema-backed adapters заменяли in-memory реализации без
переписывания domain contracts.
SQLite/ClaimRegistry production implementation остаются
следующим слоем после этих локальных инвариантов.

Временные упрощения фиксируются в `docs/r0-simplification-tracker.md`, а не
прячутся в коде.

## Предлагаемая структура репозитория

```text
src/researcher_core/
  domain/
  application/
  validation/
  ports/
  infrastructure/
  runtime/
  projections/
  api/
  cli/
tests/
  unit/
  property/
  contract/
  integration/
  golden/
docs/
  adr/
  runbooks/
```

## Быстрая проверка архитектурной здравости

Изменение нельзя принимать, если хотя бы на один вопрос нет ясного ответа:

1. Кто владеет изменяемым state?
2. Какая команда инициирует изменение?
3. Какие события и reason codes возникают?
4. Что произойдёт при повторе, timeout и падении посередине?
5. Как компонент отключается?
6. Каким тестом подтверждается контракт?
7. Можно ли заменить внешний provider без изменения domain?
8. Может ли LLM обойти кодовое решение?
9. Все ли эвристики, лимиты и пороги вынесены в versioned policy config с reason/owner/tests?
