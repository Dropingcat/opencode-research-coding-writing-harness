# R3 Validators — Continuation (для отдельной сессии ресерчера)

> Статус зафиксирован: 2026-09-03. Этот файл — точка входа для продолжения R3 в другой сессии. Всё, что нужно знать, — здесь.



## 1. Текущее состояние (проверено кодом, не на словах)

- **Код**: `src/researcher_core/r3_validators.py` — **921 строка**, **16 классов** (все валидаторы 1-11 реализованы):
  - Admission: `SourceAdmissionValidator`, `EvidenceAdmissionValidator`, `AtomicityValidator`, `NumericValidator`
  - Structure: `ScopeValidator`, `EdgeValidator`, `GraphCycleValidator`
  - Builders: `GapBuilder`, `ConflictBuilder`
  - Risk/Gate: `StructuralRiskAnalyzer`, `RecommendationGate`
  - Dataclasses: `GapDescriptor`, `ConflictDescriptor`, `StructuralRiskReport`, `RecommendationDecision`, `ValidationOutcome`
- **Тесты**: `tests/test_r3_validators.py` — **121 тест PASS** (внутри), полный набор **351 тест OK** (до последней minor-правки)。
- **Покрытие**: 94% (r3_validators.py。

- **State-машина**: `.factory_state_r3.json` — `RUNNING`, iteration 1/4, verdict `REQUEST_CHANGES` (от ревьюера)。



## 2. Что осталось доделать (единственный блокер)



### Ревьюер нашёл 5 замечаний — 4 закрыты, 1 fresh

| # | severity | статус | суть |
|---|---|---|---|
| 1 | critical | ✅ исправлено | AtomicityValidator: word-boundary (`\bи\b` и т.д.》; «кислота сильная» → PASS |
| 2 | major | ✅ исправлено | allow_title: строгий `is True` (не `bool()`; `'false'` → FAIL |
| 3 | major | ✅ исправлено | title/locator: `_clean_text()` (`.strip()`; whitespace → FAIL |
| 4 | major | ✅ исправлено | NumericValidator provenance: `_entity_namespace() != "EVD"` → WARN `numeric:bad_provenance` |
| 5 | **minor** | ⏳ **ОТКРЫТО** | NumericValidator: unit/measured_property не нормализуются через `_clean_text` |

### Дефект №5 (куда копать)

**Файл**: `src/researcher_core/r3_validators.py`, **строки ~436-476**, класс `NumericValidator.evaluate`.

**Проблема**: `unit` и `measured_property` проверяются сырым truthiness (`if not unit:`) и в `_RATIO_PROPERTIES` попадают без нормализации. Из-за этого:
- `unit="   "` проходит как настоящая единица → **PASS вместо `numeric:no_unit`**
- `measured_property=" efficiency "` + `Decimal("-1")` не попадает в `_RATIO_PROPERTIES` → **PASS вместо `numeric:negative_ratio`**

**Фальсификация (проверка)**:
```python
NumericValidator().evaluate(SimpleNamespace(
    value=Decimal("-1"), unit="%", measured_property=" efficiency ",
    provenance_evidence_id="EVD_01J7K6Y5T4D3R2A1B0C9E8F7G6"))
# до правки: result=PASS; после правки: FAIL + numeric:negative_ratio
```

**Что сделать**:
1. Нормализовать в начале `evaluate`:
   ```python
   norm_unit = _collapsed_text(unit)
   norm_property = _collapsed_text(measured_property)
   ```
2. Проверять пустоту через `norm_unit`/`norm_property` (не сырой `unit`).
3. Для ratio-membership использовать `norm_property in _RATIO_PROPERTIES`.
4. Добавить регрессии в `tests/test_r3_validators.py`:
   - `test_numeric_whitespace_unit_rejected` (unit="   " → `numeric:no_unit`)
   - `test_numeric_whitespace_ratio_property_rejected` (measured_property=" efficiency " + -1 → `numeric:negative_ratio`)



## 3. Как продолжить в новой сессии (пошагово)

1. Установить PYTHONPATH и прогнать полный набор:
   ```powershell
   $env:PYTHONPATH = "E:\барахло\Documents\Default Project\src"
   python -m unittest discover -s tests    # ожидаемо 351+ зелёных
   ```
2. Проверить фальсификацию №5 (код выше).
3. Исправить `NumericValidator` (нормализация через `_collapsed_text`。
4. Добавить 2 регрессии в тесты.

5. Прогнать полный набор заново.
6. Записать контракты воркера в JSON:
   - `worker_validators.json` (module: r3_validators, code: актуальный код файла)
7. Субмиттить в контроллер фабрики:

   ```powershell
   $h = "E:\opencode_harness"
   python "$h\scripts\code-factory\factory_ctl.py" submit worker "$p\worker_validators.json" --state "$p\.factory_state_r3.json" --module r3_validators
   python "$h\scripts\code-factory\factory_ctl.py" submit tester "$p\tester_r3.json" --state "$p\.factory_state_r3.json" --module r3_validators
   python "$h\scripts\code-factory\factory_ctl.py" submit reviewer "$p\reviewer_r3_final.json" --state "$p\.factory_state_r3.json" --module r3_validators##
   python "$h\scripts\code-factory\factory_ctl.py" finalize --state "$p\.factory_state_r3.json"
   ```
8. После finalize — обновить kanban (R3 DONE)。



## 4. Контекст для новой сессии

- **Проект**: `E:\барахло\Documents\Default Project` (researcher-core)
- **Контроллер**: `E:\opencode_harness\scripts\code-factory\factory_ctl.py`
- **State**: `.factory_state_r3.json` (RUNNING, iteration 1/4, budget 200R)
- **Код валидаторов**: `src/researcher_core/r3_validators.py`
- **Тесты**: `tests/test_r3_validators.py`
- **Ревьюерские JSON**: `reviewer_r3.json` (4 замечания, закрыты), `reviewer_r3_final.json` (1 minor, открыт)
- **Тестер**: `tester_r3.json` (PASS, 121 тест, 94% cov, полный набор 351 OK)
- **R1-entities**: уже DONE (225 тестов, контроллер подтвердил)。