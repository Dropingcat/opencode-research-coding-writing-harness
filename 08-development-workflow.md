# Рутинная разработка и сопровождение изменений

## 1. Размер изменения

Один pull request SHOULD закрывать один контракт или один вертикальный шаг. PR «добавлен весь agent framework» неприемлем. Предпочтительный порядок:

```text
schema/port
-> pure domain behavior
-> repository implementation
-> tests
-> thin integration
```

## 2. Перед началом

Для задачи фиксируются:

- пользовательский/системный outcome;
- owner state;
- затронутые contracts;
- failure modes;
- migration need;
- acceptance test;
- что намеренно не входит в задачу.

## 3. Новый компонент

Использовать `templates/component-spec-template.md`. Без owner, failure/timeout/retry, observability, disable behavior и contract tests компонент не считается спроектированным.

## 4. Изменение contract

1. Изменить schema fixture.
2. Определить backward compatibility.
3. Обновить serializer/parser.
4. Добавить migration/adapter при необходимости.
5. Обновить consumer contract tests.
6. Зафиксировать version bump.

Нельзя менять wire enum или смысл поля «заодно».

## 5. Версионирование

Раздельно версионируются:

- application release;
- DB schema;
- public contract/schema;
- skill;
- prompt template;
- tool/adapter;
- model policy;
- validator;
- domain plugin.

Один общий номер не заменяет эти версии.

## 6. Кодовые правила

- функции короткие по ответственности, но не дробятся ради числа строк;
- pure rules отделены от I/O;
- ошибки типизированы;
- mutable globals запрещены;
- time/random/env передаются dependencies;
- публичный метод имеет type hints и контракт;
- comments объясняют why/invariant, не пересказывают код;
- debt marker содержит owner/issue/reason либо не принимается;
- paths через `pathlib.Path`;
- UTF-8 и UTC;
- `Decimal` для контролируемых quantities.

## 7. Review checklist

Reviewer проверяет:

1. не получил ли LLM новый путь изменения state;
2. не появился ли второй источник истины;
3. атомарна ли mutation;
4. определён ли повтор;
5. есть ли timeout у I/O;
6. не скрыт ли новый hardcode в prompt/YAML;
7. сохраняется ли provenance;
8. есть ли negative/failure tests;
9. как отключить изменение;
10. обновлены ли docs/ADR.

## 8. Feature flags

Флаг допустим для миграции authority или рискованного adapter. Он имеет owner, default, expiry и removal issue. Постоянные флаги без cleanup запрещены.

## 9. Миграции данных

Перед миграцией: backup, dry-run report, count expectations. Во время: per-record/field before-after audit и reason. После: totals, invariant validation, sample verification. Нельзя смешивать schema migration и семантическую переработку данных без отдельного плана.

## 10. Definition of Done изменения

- код и schemas;
- unit/contract/integration tests по уровню;
- failure path;
- observability;
- documentation;
- migration/rollback или явное `not applicable`;
- никаких новых warnings;
- golden fixture обновлён только с объяснённым изменением поведения.

## 11. Запрещённые сокращения пути

- править status SQL-запросом;
- лечить schema mismatch regex-ом без quarantine;
- добавлять retries вокруг всех исключений;
- передавать модели всю историю «чтобы разобралась»;
- использовать writer для поиска недостающих фактов;
- принимать output по принципу «модель уверена»;
- добавлять новый framework вместо реализации одного port.
