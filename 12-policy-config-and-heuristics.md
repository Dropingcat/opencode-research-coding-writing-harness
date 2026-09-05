# Policy Config и управление эвристиками

## 0. Назначение

Этот документ фиксирует обязательное правило для `Researcher Core`:

> Все эвристики, пороги, лимиты, веса, числа проходов, требования к источникам и stop-условия MUST жить в едином versioned policy config, а не в коде, prompt-ах или локальных YAML-обрывках.

Даже временная константа не пишется прямо в код как `3`, `5`, `0.7`, `10`, `max_results=20`. Если значение временное, оно всё равно заносится в config с комментарием:

```text
что означает;
почему выбрано;
кто владелец;
какой тест/лог должен подтвердить или пересмотреть;
когда пересмотреть.
```

Главная причина: researcher не должен превращать технический лимит в эпистемическую уверенность.

```text
3 источника найдено
≠
истина установлена
```

```text
5 проходов выполнено
≠
все тайны предмета познаны
```

```text
budget исчерпан
≠
исследование complete
```

---

## 1. Инвариант

### 1.1 Запрет hardcoded heuristics

Запрещено хардкодить в application/runtime/validators/adapters:

```text
число источников;
число проходов;
depth_min/depth_max;
beam width;
порог similarity;
порог title match;
число retries;
timeout;
лимит размера документа;
минимальное число independent evidence roots;
минимальное покрытие claims;
confidence caps;
scope mismatch policy;
source class weights;
priority weights;
stop windows;
parser fallback thresholds;
countersearch requirements.
```

Код может иметь только безопасные технические defaults для загрузки config-а, например:

```text
если config не найден -> fail closed;
если policy key отсутствует -> typed configuration error;
если версия policy несовместима -> run не стартует.
```

### 1.2 Prompt не является config

Нельзя писать в prompt:

```text
найди 3 источника;
сделай 5 итераций;
если 2 статьи согласны, считай подтверждено;
confidence 0.8.
```

Prompt может получить уже выбранную policy как read-only context:

```text
Для этой операции policy требует minimum_independent_evidence_roots=2.
Если не выполнено — верни finding, не повышай статус.
```

---

## 2. Почему это критично

### 2.1 Одинаковые числа имеют разный смысл в разных доменах

Три источника в одном случае могут быть много:

```text
редкий исторический документ;
архивное свидетельство;
узкая техническая спецификация;
первичный стандарт.
```

И ничтожно мало в другом:

```text
клиническая рекомендация;
психиатрический вывод;
эпидемиология;
агротехническая рекомендация для разных регионов;
общая причинная гипотеза.
```

Поэтому `source_count >= 3` не может быть глобальным правилом.

### 2.2 Количество источников не равно независимости

```text
10 пересказов одной статьи
```

это один evidence root, а не десять подтверждений.

Policy должна различать:

```text
sources_seen
sources_admitted
evidence_spans_admitted
independent_evidence_roots
source_lineage_clusters
```

### 2.3 Технический stop не равен epistemic complete

Если остановились из-за:

```text
budget exhausted
depth limit
provider unavailable
parser failed
no accessible source
```

результат должен быть:

```text
PARTIAL / BLOCKED / UNRESOLVABLE
```

а не `SUPPORTED` или `COMPLETE`.

---

## 3. Единый policy config

### 3.1 Расположение

Предлагаемый путь:

```text
config/research_policy.yaml
```

Для локального opencode-профиля:

```text
C:\Users\Arhys\.config\opencode\researcher\research_policy.yaml
```

Для каждого run в manifest сохраняется:

```text
policy_path
policy_version
policy_hash
policy_profile_id
resolved_policy_snapshot.json
```

Run всегда использует frozen resolved policy snapshot, чтобы последующее изменение config-а не переписало историю.

### 3.2 Policy layering

Policy собирается слоями:

```text
base policy
  ↓
risk class policy
  ↓
domain profile policy
  ↓
task type policy
  ↓
run override, если разрешён
```

При конфликте:

```text
hard safety rule > risk class > domain profile > task type > base > run override
```

Run override не может ослабить safety/admission requirements без human authorization.

---

## 4. Обязательные поля для любой эвристики

Любая эвристика в config должна иметь не только значение, но и metadata.

```yaml
heuristic_id: min_independent_evidence_roots.default
value: 2
unit: roots
applies_to:
  claim_kinds: [observational, experimental_result]
  risk_classes: [low, medium]
reason: >
  Минимум два независимых evidence root снижает риск перепечатки одного источника.
  Это не доказывает истину, а только разрешает переход из OPEN при совпадении scope.
owner: researcher-core
introduced_in: "0.1.0"
review_after:
  runs: 50
  or_date: "2026-10-01"
evidence_for_value:
  - synthetic_fixture
  - malina_fixture
failure_if_wrong:
  - false_supported_from_single_lineage
tests:
  - test_min_independent_roots_blocks_single_lineage
```

Минимальный metadata-набор:

```text
id
value
unit
applies_to
reason
owner
introduced_in
review_after
failure_if_wrong
tests
```

---

## 5. Типы policy values

### 5.1 Research depth

```yaml
research_depth:
  depth_min:
    value: 5
    reason: "Минимальный BIDR-цикл: intent/domain/questions/claims/evidence."
  depth_max:
    value: 10
    reason: "Резак против бесконечного поиска; не означает completeness."
  on_depth_limit:
    result_status: partial
    create_gap: depth_limit_reached
```

### 5.2 Evidence requirements

```yaml
evidence_requirements:
  default:
    minimum_independent_evidence_roots: 2
    require_countersearch_for_high_impact: true
    allow_secondary_only: qualified
  clinical:
    minimum_independent_evidence_roots: 3
    require_systematic_review_or_guideline_for_recommendation: true
    human_review_required_for_patient_specific: true
  history:
    minimum_independent_witnesses: 2
    allow_single_primary_source: qualified
    require_source_criticism: true
```

### 5.3 Search limits

```yaml
search_limits:
  max_queries_per_gap:
    value: 6
    reason: "Ограничение стоимости; при исчерпании создаётся PARTIAL gap, а не UNSUPPORTED."
  max_sources_opened_per_query:
    value: 8
  max_total_sources_per_run:
    value: 80
```

### 5.4 Parser thresholds

```yaml
parser_policy:
  min_text_coverage_ratio:
    value: 0.75
    on_fail: run_fallback_parser
  table_conflict_blocks_claim_kinds:
    - quantitative
    - experimental_result
  formula_conflict_requires_human_review: true
```

### 5.5 Routing thresholds

```yaml
routing:
  semantic_route_thresholds:
    materials.physics: 0.72
    biomedicine.clinical: 0.80
    philosophy.argument: 0.68
  on_ambiguous_multi_route: create_route_conflict
```

Важно:

```text
router score локален router-у;
он не становится claim confidence.
```

### 5.6 Validation severity

```yaml
validation_policy:
  quantity_without_provenance:
    severity: high
    writer_eligibility: forbidden_for_numeric_sentence
  scope_major_shift:
    severity: high
    relation_status: qualified
  single_lineage_support:
    severity: medium
    writer_eligibility: qualified
```

---

## 6. Reason codes вместо магических чисел

Каждый policy decision должен выдавать reason codes.

Примеры:

```text
POLICY_DEPTH_LIMIT_REACHED
POLICY_BUDGET_EXHAUSTED_PARTIAL
POLICY_MIN_ROOTS_NOT_MET
POLICY_COUNTERSEARCH_REQUIRED
POLICY_SINGLE_LINEAGE_ONLY
POLICY_SCOPE_MAJOR_SHIFT_BLOCKS_WRITER
POLICY_SOURCE_COUNT_NOT_INDEPENDENCE
POLICY_PROVIDER_FAILURE_NOT_EVIDENCE_ABSENCE
POLICY_HEURISTIC_UNCALIBRATED
```

Reason code — stable API. Новый code добавляется только с тестом и описанием.

---

## 7. Как агент должен говорить о неполноте

Запрещённые формулировки без достаточной policy-основы:

```text
доказано;
окончательно подтверждено;
источники показывают;
наука считает;
полностью изучено;
нет данных, значит неверно.
```

Правильные формулировки:

```text
в рамках найденных источников;
при текущем budget;
для указанного scope;
найдены N admitted evidence spans из M independent roots;
остаются gaps;
результат partial из-за budget/depth/provider limit;
countersearch не выполнен / выполнен;
источники не найдены — это не evidence of absence.
```

WriterContext должен передавать writer-у не только claims, но и allowed wording.

---

## 8. Audit требований к policy

Каждый run должен позволять восстановить:

```text
почему было 3 прохода, а не 5;
почему требовалось 2 independent roots;
почему этот claim получил QUALIFIED, а не ALLOWED;
почему поиск остановился;
почему writer не получил рекомендацию;
какое policy значение это решило;
какая версия policy действовала.
```

В service log пишется:

```text
policy_id
policy_hash
heuristic_id
value
reason_code
decision
target_id
```

---

## 9. Config linting

Перед запуском runtime выполняется `policy lint`.

Lint должен проверять:

```text
нет эвристики без reason;
нет числового значения без unit;
нет threshold без applies_to;
нет stop condition без result_status;
нет retry без side_effect_class;
нет source count policy без independence policy;
нет domain override, ослабляющего safety rule;
нет неизвестного reason code;
нет устаревшего policy key;
```

Если lint падает, run не стартует.

---

## 10. Технический долг

Если приходится добавить сомнительную эвристику, она оформляется явно:

```yaml
heuristic_id: temporary.malina_humates_numeric_gap
value: true
status: tech_debt
reason: >
  В malina fixture числовой диапазон 15-30% часто извлекается без локального evidence span.
  Временно блокируем writer для таких quantities до появления NumericValidator v0.2.
owner: researcher-core
remove_after:
  issue: RSRCH-17
  condition: "NumericValidator extracts local provenance for percentage ranges"
tests:
  - test_humates_percent_range_without_span_forbidden
```

Запрещено:

```text
TODO: потом вынести в config
```

Правильно:

```text
вынести в config сейчас, даже если значение плохое;
пометить как tech_debt;
добавить remove_after.
```

---

## 11. Минимальный первый config

Для R0-R3 достаточно одного файла:

```text
config/research_policy.yaml
```

С секциями:

```text
schema_version
policy_id
reason_codes
id_policy
status_policy
transaction_policy
admission_policy
validation_policy
quantity_policy
scope_policy
gap_policy
conflict_policy
structural_risk_policy
writer_policy
test_fixture_policy
```

Search/planner/depth можно добавить позже, но если в коде появляется хоть один лимит поиска или проходов, он сразу идёт в config.

---

## 12. Definition of Done для policy layer

Policy layer считается минимально готовым, если:

```text
в коде нет hardcoded epistemic thresholds;
policy загружается и валидируется схемой;
policy snapshot сохраняется в run manifest;
каждый validator decision содержит reason_code;
каждый stop/partial/block объясняется policy key;
есть тест, что отсутствие обязательного policy key блокирует run;
есть тест, что source_count без independence не может дать ALLOWED;
есть тест, что budget/depth exhaustion даёт PARTIAL, не COMPLETE.
```
