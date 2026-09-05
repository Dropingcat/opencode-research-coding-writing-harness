# Инженерные принципы и boring defaults

## 1. Приоритет проекта

Главная цель — не максимальная агентность, а предсказуемая система, которую можно запустить, остановить, воспроизвести, проверить и починить. Любая интеллектуальная сложность должна находиться за простым типизированным контрактом.

## 2. Hard invariants

1. LLM MUST NOT изменять authoritative state напрямую.
2. `ClaimProposal` MUST NOT считаться `Claim` до admission.
3. Запись эпистемического графа MUST проходить через `ClaimRegistry` и `GraphTransaction`.
4. Исторические события MUST быть append-only.
5. Markdown MUST NOT использоваться как state store.
6. `Source`, `Evidence` и relation к claim MUST быть разными сущностями.
7. Claim MUST NOT хранить parent/child arrays; зависимости живут только в `GraphEdge`.
8. Универсальный `confidence: float` MUST NOT определять epistemic state.
9. Writer MUST NOT исследовать, выбирать ссылки по памяти или повышать claim status.
10. Tool call MUST проходить code gate независимо от текста prompt.
11. Retry MUST учитывать idempotency и side effects.
12. Сбой MUST NOT оставлять ссылочно или транзакционно повреждённый граф.

## 3. Базовый технологический набор

На первом этапе применяются:

- Python 3.12+;
- Pydantic v2 для внешних contracts и validation boundary;
- стандартные `dataclasses` MAY применяться для внутренних immutable value objects;
- SQLite в WAL mode;
- SQL migrations обычными versioned `.sql` файлами;
- `pytest`, `hypothesis`, `ruff`, `mypy` или `pyright`;
- `asyncio` только на границе I/O;
- JSON/JSONL и Markdown как переносимые artifacts;
- стандартный `logging` со структурированным formatter либо минимальная стабильная библиотека;
- один process runtime до появления измеренной необходимости в распределении.

Запрещено вводить Kafka, Kubernetes, graph database, workflow engine, vector database или service mesh «на будущее». Их появление требует ADR с измеренным ограничением текущего решения.

## 4. Правило одной очевидной реализации

Для каждого механизма сначала выбирается один reference path:

- один SQLite repository;
- один LocalCorpus adapter;
- один ModelGateway adapter;
- один CLI entry point;
- один canonical serializer;
- одна policy вычисления writer eligibility.

Абстракция вводится там, где уже видна сменяемая граница, но в первой версии имеет одну реализацию. Нельзя создавать фабрики фабрик и универсальные plugin DSL до появления второго реального варианта.

## 5. Явное лучше неявного

MUST быть явными:

- owner state;
- input/output schema;
- timeout;
- retry policy;
- idempotency key;
- side-effect class;
- expected revision;
- reason code;
- schema и implementation versions;
- budget consumption;
- stop reason.

Нельзя полагаться на имя файла, порядок импорта, глобальный singleton, текущую директорию, скрытую переменную окружения или «обычно такой JSON приходит».

## 6. Синхронное ядро, асинхронная периферия

Domain и validators SHOULD быть синхронными и чистыми. Async используется в scheduler, adapters, сеть/диск I/O. Это упрощает тесты и исключает случайные event-loop зависимости внутри правил.

## 7. Ошибка — часть контракта

Исключение без типа и reason code не является API. Ожидаемые ошибки возвращаются как typed outcomes. Неожиданные invariant violations могут поднимать исключение, но controller обязан записать failure event и завершить run контролируемо.

## 8. Консервативные зависимости

Новая dependency принимается, если:

1. закрывает конкретную задачу лучше небольшой локальной реализации;
2. активно поддерживается;
3. не протаскивает тяжёлый runtime;
4. имеет понятную лицензию;
5. может быть изолирована за port;
6. имеет version pin и contract test.

SDK внешних providers никогда не импортируются в `domain` и `application`.

## 9. Ограниченная магия

Декораторы MAY регистрировать metadata, но MUST NOT скрывать I/O, транзакции и state transitions. Dependency injection выполняется обычными constructors. Глобальный service locator запрещён.

## 10. Решения по умолчанию

| Вопрос | Default |
|---|---|
| Хранилище | SQLite |
| Конкурентность | optimistic revisions + небольшой worker pool |
| Доставка локальных jobs | transactional outbox + polling |
| Serialization | canonical JSON UTF-8 |
| Время | timezone-aware UTC |
| Числа | `Decimal` для значимых величин |
| IDs | type prefix + ULID |
| Повтор | idempotency key |
| Доступ | default deny |
| Неопределённость | `UNKNOWN`/typed flags, не выдуманный score |
| Отказ provider | typed failure; fallback только по policy |
| Изменение схемы | явная migration |

## 11. YAGNI с сохранением швов

Не реализуем заранее распределённость, но сохраняем command envelope. Не строим plugin marketplace, но вводим manifest contract. Не включаем event sourcing как религию, но храним append-only события и materialized state. Не строим универсальную онтологию, но регистрируем domain scopes.

## 12. Когда допускается сложное решение

Только если есть:

- воспроизводимый кейс, где boring default недостаточен;
- метрика или failure report;
- ADR с альтернативами;
- migration и rollback plan;
- owner;
- тест, доказывающий необходимость.

