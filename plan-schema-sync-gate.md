# План реализации SED-решения (Schema Evolution Desynchronization)

## Контекст
Проблема: код ожидает схему v2 (CAP, variants, diff, card coverage), DOM-БД отдаёт v1.
Решение распределено в три блока плана r50:

| Блок | Ветка | Название | Статус |
|------|-------|----------|--------|
| П1.1 | IA100 | Schema version per branch (Data Contract) | Архитектура |
| П6.1 | IF200 | Pre-flight Schema Sync Gate | Имплементация |
| П9.1 | II100 | Schema Versioning API (целевая архитектура M3) | Roadmap |

## Этап 1: П1.1 — Архитектурная фиксация (СЕЙЧАС)
**Цель:** Зафиксировать инвариант «каждая ветка DOM имеет schema_version».

- [x] Decision claim 5583c1f6: M2 замыкается через schema_version per branch
- [x] Evidence claim cfd291b1: HI baseline для верификации polyfill
- [x] Decision claim a3ce58a0: audit trail (GF fix) включён в schema version
- [ ] **Действие:** Вписать schema_version в SKILL.md или README как обязательное поле header claim
- [ ] **Критерий:** При dom_plan_ingest каждая ветка получает property `schema_version: "1.0"`

## Этап 2: П6.1 — Pre-flight Schema Sync Gate (СЕЙЧАС)
**Цель:** Создать `scripts/schema_sync_gate.py`.

### Шаг 2.1: Скелет скрипта
- [x] Decision claim cfa3c21d: FAIL-1b + GB-GE fix через gate
- [x] Risk claim cf1e870e: 5 рисков оценены

### Шаг 2.2: Реализация (основная работа)
- [ ] **Файл:** `scripts/schema_sync_gate.py`
- [ ] Логика:
  ```python
  REQUIRED_FIELDS_V2 = ["CAP", "variants", "diff", "card_coverage"]
  
  def check_and_migrate_plan_item(svc, task_path, principal="system_schema_gate"):
      1. Получить header claim (dom_task_claims → defines)
      2. Проверить missing_fields
      3. Если всё ок → return (skip)
      4. Если поля отсутствуют → safe_merge
      5. Записать в watcher.log
  ```
- [ ] **Безопасность:** `dom_annotate` (property) для установки schema_version, `dom_update` с `expected_current` для обогащения полей
- [ ] **Интеграция:** Вызов перед `brief.py` в hook sequence

### Шаг 2.3: Верификация
- [ ] **Тест А:** Дамп r23 без CAP → schema_sync_gate → brief.py парсит OK, CAP ≠ None
- [ ] **Тест Б:** Дамп r23 с CAP → schema_sync_gate → unchanged (idempotent)
- [ ] **Тест В:** Одновременный вызов двух gate → REVISION_CONFLICT → retry

## Этап 3: П9.1 — Schema Versioning API (ПОТОМ, M3)
- [ ] Запланировано после стабилизации Variant B
- [ ] Зависит от: П6.1 working in production, П1.1 validated

## Риски (из claim cf1e870e)

| # | Риск | Уровень | Митигация |
|---|------|---------|-----------|
| R1 | REVISION_CONFLICT при конкурентном доступе | СРЕДНИЙ | expected_current + retry |
| R2 | Неточный синтезированный CAP | НИЗКИЙ | fallback + watcher.log + человеческая проверка |
| R3 | Задержка старта ~1-2 сек | НИЗКИЙ | Skip при schema_version ≥ required |
| R4 | Нарушение append-only | **ВЫСОКИЙ** | Только annotate/property; dom_update с revision check |
| R5 | Устаревание списка полей | СРЕДНИЙ | Константа с комментарием, обновляется при смене схемы |

## Порядок действий

1. ✅ DOM-записи сделаны
2. ⬜ Реализация schema_sync_gate.py
3. ⬜ Скрипт интеграции в hook sequence
4. ⬜ Unit-тесты (A, B, C)
5. ⬜ Live-верификация: HI baseline → после gate → замер CAP