# Периферия: adapters, skills, tools, hooks и plugins

## 1. Общий закон

Периферия заменяема и недоверенна. Она получает typed request, возвращает typed observation/proposal и не пишет в authoritative state.

## 2. Capability registry

Core запрашивает capability:

```text
search.academic
search.academic_ru
search.web
search.local
source.fetch
metadata.resolve
citation.follow
retraction.check
llm.extract_claims
llm.assess_relation
code.compute_numeric
```

Provider выбирается registry по policy, availability, cost и health.

## 3. Adapter descriptor

Обязательные поля:

- ID/version;
- capabilities;
- input/output schema versions;
- timeout;
- retry classification;
- idempotency semantics;
- cost model;
- data/network policy;
- max payload;
- health check;
- disable behavior.

## 4. Search adapters

Порядок подключения:

1. `LocalCorpusAdapter` — reference implementation и offline tests;
2. metadata resolver;
3. один академический provider;
4. web search/fetch;
5. остальные providers только по измеренному покрытию.

Adapters возвращают `SourceCandidate`, а не admitted Source.

## 5. ModelGateway

Gateway нормализует provider APIs, structured output, usage, timeout, rate limit и errors. Model name выбирается policy; domain не знает provider SDK.

Prompt version, model policy, sampling policy и context hash сохраняются в OperationAttempt.

## 6. Skill

Skill — декларативный workflow contract: triggers, steps, executors, context recipe, allowed capabilities, schemas, transitions, fallback, budgets и version. Skill не получает универсальный Python callback с полным доступом.

## 7. Tool

Tool объявляет side-effect class:

- `READ_ONLY`;
- `REVERSIBLE_WRITE`;
- `IRREVERSIBLE_WRITE`.

Tool Gate проверяет actor, skill, run policy, user authority, payload hash, budget и target. Tool output считается observation.

## 8. Hooks

Hooks существуют только в зарегистрированных точках. У каждого timeout и declared mutation rights. `after_commit` не откатывает commit; он создаёт compensating command.

Hook SHOULD использоваться для telemetry, policy checks и projections. Он SHOULD NOT содержать основной workflow.

## 9. Plugins

Минимальный manifest:

```yaml
id: domain.agronomy
version: 0.1.0
core_api: ">=1.0,<2.0"
schemas: []
validators: []
skills: []
adapters: []
migrations: []
permissions: []
```

Plugin загружается только после compatibility и contract tests. IDs глобально уникальны.

## 10. Legacy scripts

Подключаются через `HermesLegacyAdapter` по subprocess/file contract. Adapter нормализует Windows/Linux paths, ограничивает env/cwd/time/output, проверяет schema и записывает operation events. Legacy script не получает DB credentials.

## 11. Failure and fallback

Fallback выполняется только если указан policy и failure class разрешает замену. Fallback не должен незаметно менять epistemic требования: например, web snippet не заменяет full-text evidence без соответствующей qualification.

## 12. Contract testing

Каждый adapter обязан пройти:

- valid request/response;
- malformed response;
- timeout;
- transient/permanent error;
- duplicate/replay;
- max payload;
- disabled mode;
- provenance completeness;
- отсутствие state write.

## 13. Domain capability blocks

Доменные skills/tools не перечисляются ad hoc внутри prompt-ов. Они сведены в
единый реестр `14-domain-capability-blocks.md` по блокам:

- `domain.physics`;
- `domain.chemistry`;
- `domain.mathematics`;
- `domain.shared_research_infrastructure`.

Этот реестр используется при восстановлении библиотек с GitHub/server dump и при
подключении существующих opencode skills после переезда. Любой восстановленный
tool сначала получает adapter descriptor, bubble test и policy keys, и только
после этого может использоваться в researcher runtime.
