# Service Artifact Specification: эталон сервисного вывода researcher-а

## 0. Назначение

Этот документ задаёт не пользовательский Markdown-отчёт, а **сервисный артефакт исследования** — подробный машинно-читаемый snapshot, по которому разработчик, validator, writer, auditor и UI могут понять:

```text
что было исследовано;
какие claims появились;
откуда они появились;
какие evidence spans их поддерживают или опровергают;
какие числа контролируются отдельно;
какие assumptions, gaps и conflicts блокируют выводы;
какие policy-правила приняли решения;
какие функции/капсулы породили каждую часть артефакта;
что writer имеет право сказать пользователю.
```

Главный принцип:

> Сервисный артефакт должен быть достаточно подробным, чтобы по нему можно было проектировать функции ядра и проверять связку `function -> output field -> validation/audit`.

---

## 1. Что это за артефакт

Сервисный артефакт — это frozen projection текущего run-а.

Он не заменяет:

```text
SQLite repository;
event log;
raw_report.md;
final_answer.md.
```

Он является экспортируемой диагностической проекцией:

```text
repository + events + graph snapshot + policy snapshot
  ↓
service artifact builder
  ↓
research_service_snapshot.yaml/json
```

Форматы:

```text
YAML — для человека и fixtures;
JSON — для API/tests.
```

YAML и JSON обязаны быть семантически эквивалентны.

---

## 2. Минимальная структура верхнего уровня

```yaml
schema_version: "research-service-artifact/0.2"
artifact_type: "research_service_snapshot"
artifact_id: "RSA-..."
fixture_id: null

artifact_manifest: {...}
policy: {...}
run: {...}
task_ledgers: {...}

categories: [...]
domain_profiles: [...]

source_registry: {...}
document_registry: {...}
source_versions: {...}
report_spans: {...}

claim_proposals: [...]
claims: [...]
claim_projections: {...}
claim_assemblies: [...]

quantities: {...}
evidence_spans: {...}
graph_edges: [...]
derivations: {...}
assumptions: {...}
gaps: {...}
conflicts: {...}
recommendations: {...}

validation_findings: [...]
validation_events: [...]
capsule_runs: [...]
route_decisions: [...]
research_queue: [...]

structural_risk: {...}
writer_context: {...}
service_summary: {...}
audit_trail: {...}
diagnostics: {...}
export_policy: {...}
schema: {...}
```

Правило:

```text
claims/sources/evidence/edges/events являются authoritative projection;
counts, summaries и writer_context являются derived projection.
```

---

## 3. Artifact manifest

Каждый сервисный артефакт MUST иметь manifest.

```yaml
artifact_manifest:
  generated_at: "2026-08-29T12:00:00Z"
  generator:
    component: "ServiceArtifactBuilder"
    version: "0.1.0"
    code_hash: null
  run_id: "RUN-MALINA-001"
  graph_snapshot:
    id: "GS-MALINA-001"
    revision: 42
    hash: "sha256:..."
  policy_snapshot:
    policy_id: "research_policy_fixture_malina_v0"
    policy_version: "0.1.0"
    policy_hash: "sha256:..."
  input_artifacts:
    raw_report:
      path: "C:/Users/Arhys/Downloads/malina-srednyaya-polosa-agrotehnika-2026-08-25 (1).md"
      content_hash: "sha256:..."
      artifact_role: "raw_report"
    source_report_claims:
      path: null
      content_hash: null
  generated_artifacts:
    - name: "claims"
      path_in_artifact: "$.claims"
      generated_by: "ClaimExtractionCapsule/run-001"
    - name: "quantities"
      path_in_artifact: "$.quantities"
      generated_by: "QuantityExtractionCapsule/run-002"
    - name: "writer_context"
      path_in_artifact: "$.writer_context"
      generated_by: "WriterContextBuilder/run-001"
```

Зачем:

```text
без manifest непонятно, какая версия отчёта, policy и graph дала этот вывод.
```

---

## 4. Policy block

```yaml
policy:
  policy_id: "research_policy_fixture_malina_v0"
  policy_version: "0.1.0"
  policy_hash: "sha256:..."
  validation_mode: "internal_report_trace_only"
  external_verification: false
  policy_profile:
    base: "base/researcher-core-v0"
    domain: "agronomy/raspberry-v0"
    task_type: "practical_review_trace_fixture"
  note: >-
    Fixture проверяет структуру трассировки, а не истинность источников.
  active_heuristics:
    - heuristic_id: "writer.block_numeric_without_provenance"
      value: true
      reason_code: "POLICY_QUANTITY_PROVENANCE_REQUIRED"
    - heuristic_id: "gap.priority.lexicographic"
      value: "enabled"
      reason_code: "POLICY_PRIORITY_NOT_CONFIDENCE"
```

Правило:

```text
каждое решение в writer_context/research_queue/validation должно ссылаться на policy или reason_code.
```

---

## 5. Run block

```yaml
run:
  run_id: "RUN-MALINA-001"
  research_question:
    id: "RQ001"
    text: "..."
    question_type: "multi_domain_practical_review"
    scope_id: "SC-RQ001"
    required_output: ["agronomic_overview", "season_calendar", "practical_recommendations"]
    risk_class: "medium"
  status:
    execution_status: "COMPLETED"
    epistemic_status: "PARTIAL"
    writer_status: "PROJECTABLE_WITH_RESTRICTIONS"
  stop:
    stop_reason: "source_report_complete_but_epistemic_gaps_remain"
    stop_class: "PARTIAL_NOT_COMPLETE"
    reason_codes:
      - "POLICY_INTERNAL_TRACE_ONLY"
      - "OPEN_HIGH_IMPACT_GAPS_REMAIN"
```

Важно:

```text
execution_status != epistemic_status != writer_status.
```

---

## 6. Claim model в сервисном артефакте

Claim должен иметь больше степеней свободы, чем один `status`.

### 6.1 Правильный claim record

```yaml
claims:
  - id: "C_POOR_002"
    revision: 1
    proposition: "На бедной почве предлагается 60-100 кг N/га."
    category: "CAT_POOR_SOIL"
    claim_kind: "RECOMMENDATION"
    origin_type: "REPORT_INFERENCE"
    modality: "NORMATIVE_PRACTICAL"
    polarity: "POSITIVE"
    quantifier: null
    scope_id: "SC_POOR_SOIL_RASPBERRY"
    source_span_ref: "RS-POOR-002"
    created_by:
      actor_type: "capsule"
      actor_id: "ClaimExtractionCapsule"
      run_ref: "CAP-CLAIM-001"
    created_at: "2026-08-29T12:00:00Z"
    states:
      verifiability: "VERIFIABLE"
      admission: "ADMITTED"
      evidence_state: "INSUFFICIENT"
      derivation_state: "DERIVED_WITH_UNJUSTIFIED_ASSUMPTION"
      conflict_state: "NO_DIRECT_CONFLICT"
      gap_state: "OPEN_BLOCKING_GAPS"
      writer_eligibility: "FORBIDDEN_AS_FACT"
      review_state: "AUTOMATED_ONLY"
    tags:
      - "raspberry"
      - "nitrogen"
      - "poor_soil"
    quantities:
      - "Q031"
    validation_summary:
      latest_event_refs: ["VE003"]
      blocking_gap_refs: ["G020", "G021"]
      reason_codes:
        - "DEPENDS_ON_UNSUPPORTED_ASSUMPTION"
        - "RANGE_TRANSFORM_NOT_REPRODUCIBLE"
    writer_policy_preview:
      eligibility: "FORBIDDEN_AS_FACT"
      derived_from: "$.writer_context"
      authoritative: false
```

### 6.2 Что запрещено внутри claim

Claim record MUST NOT содержать authoritative:

```text
depends_on
derived_from
gaps
conflicts
children
parents
```

Эти связи живут в `graph_edges`.

Разрешены только derived previews с явной маркировкой:

```yaml
computed_links_preview:
  authoritative: false
  generated_from: "$.graph_edges"
```

---

## 7. Status axes

Нельзя смешивать `DERIVED`, `EXTRAPOLATION`, `SUPPORTED`, `BLOCKED` в одном поле.

### 7.1 Оси состояния claim-а

```yaml
states:
  verifiability: "VERIFIABLE | UNVERIFIABLE_AS_STATED | UNDERDEFINED | NOT_CHECKWORTHY"
  admission: "PROPOSED | ADMITTED | REJECTED | QUARANTINED"
  evidence_state: "UNASSESSED | INSUFFICIENT | SUPPORTED_IN_REPORT | SUPPORTED_EXTERNAL | PARTIALLY_SUPPORTED | MIXED | CONTRADICTED"
  derivation_state: "NOT_DERIVED | DERIVED_REPRODUCIBLE | DERIVED_NOT_REPRODUCIBLE | DERIVED_WITH_UNJUSTIFIED_ASSUMPTION"
  extrapolation_state: "NO_EXTRAPOLATION | EXPLICIT_EXTRAPOLATION | HIDDEN_EXTRAPOLATION | BLOCKING_EXTRAPOLATION"
  conflict_state: "NO_DIRECT_CONFLICT | CONFLICT_MEMBER | CONFLICT_BLOCKED | CONFLICT_UNRESOLVED"
  gap_state: "NO_OPEN_GAPS | OPEN_NONBLOCKING_GAPS | OPEN_BLOCKING_GAPS"
  writer_eligibility: "ALLOWED | QUALIFIED | FORBIDDEN_AS_FACT | FORBIDDEN_AS_RECOMMENDATION"
  review_state: "AUTOMATED_ONLY | HUMAN_REVIEWED | EXPERT_REVIEWED"
```

### 7.2 Зачем столько осей

Пример:

```text
C_CHIT_002 может быть:
verifiability=VERIFIABLE
admission=ADMITTED
evidence_state=PARTIALLY_SUPPORTED
extrapolation_state=EXPLICIT_EXTRAPOLATION
writer_eligibility=QUALIFIED
```

Это точнее, чем один `status=EXTRAPOLATION`.

---

## 8. Graph edges как единственный источник связей

### 8.1 Edge record

```yaml
graph_edges:
  - id: "EDGE-DER-001"
    from: "C_NUTR_001"
    to: "C_POOR_002"
    relation: "DERIVED_FROM"
    edge_layer: "EPISTEMIC"
    status: "VALID_STRUCTURE_ONLY"
    created_by:
      actor_id: "DerivationBuilder"
      run_ref: "CAP-DER-001"
    validation_flags:
      - "OUTPUT_RANGE_NOT_FULLY_EXPLAINED"
    metadata:
      derivation_id: "D001"
      inference_type: "heuristic_scale_up"
      directness: null
      scope_match: "PARTIAL"
    policy_refs:
      - policy_key: "validation.derivation.requires_reproducible_formula"
        reason_code: "RANGE_TRANSFORM_NOT_REPRODUCIBLE"
```

### 8.2 Edge relation vocabulary

```text
PRODUCED
SUPPORTS
PARTIALLY_SUPPORTS
CONTRADICTS
BACKGROUNDS
DERIVED_FROM
ASSUMES
GENERALIZES
EXTRAPOLATES_FROM
CAUSES
CORRELATES_WITH
JUSTIFIES
DEPENDS_ON
BLOCKS
CREATES_GAP
RESOLVES
INCLUDED_IN
CHANGED_STATUS_OF
TRIGGERED
SUPERSEDES
```

Правило:

```text
связь считается существующей только если есть edge;
списки внутри узлов не являются authoritative.
```

---

## 9. Evidence spans уровня сервиса

Минимум `source_ref + report_location` недостаточен для сервисного уровня.

### 9.1 Evidence record

```yaml
evidence_spans:
  E010:
    source_refs: ["S2"]
    source_version_id: "SV-S2-001"
    locator:
      locator_type: "report_span"
      report_file: "malina-srednyaya-polosa-agrotehnika-2026-08-25 (1).md"
      section: "§4.1 Потребность в азоте"
      lines: [96, 100]
      char_range: null
      page: null
      table: null
      row: null
      column: null
    exact_text: "Взрослый плодоносящий куст: ... 40-80 кг N/га ..."
    context_before: "### 4.1 Потребность в азоте (N) — научно подтверждено [S2, S3]"
    context_after: "Сроки: ранней весной..."
    content_hash: "sha256:..."
    extraction:
      method: "report_line_locator"
      capsule_run_ref: "CAP-EVID-001"
      parser_version: "manual-fixture/v0"
    admission:
      status: "ADMITTED"
      mode: "INTERNAL_REPORT_SPAN_ONLY"
      reason_codes:
        - "EXPLICIT_SOURCE_REFERENCE"
        - "SPAN_EXISTS_IN_REPORT"
    limitations:
      - "original_source_not_refetched"
```

### 9.2 Service-level evidence SHOULD include

```text
source_version_id;
locator;
exact_text;
context_before;
context_after;
content_hash;
extraction method;
admission status;
limitations;
relation edges to claims.
```

Relation to claim хранится не внутри evidence, а в `graph_edges`:

```yaml
- id: "EDGE-SUP-010"
  from: "E010"
  to: "C_NUTR_001"
  relation: "SUPPORTS"
  metadata:
    directness: "DIRECT"
    scope_match: "MATCH"
```

---

## 10. Source registry уровня сервиса

```yaml
source_registry:
  S2:
    source_type: "scientific_article"
    title: "Rempel, Strik, Righetti (2004), Uptake, Partitioning, and Storage of Fertilizer Nitrogen in Red Raspberry"
    identity:
      doi: null
      pmid: null
      isbn: null
      canonical_url: "https://journals.ashs.org/downloadpdf/journals/jashs/129/3/article-p439.pdf"
      title_normalized: "uptake partitioning and storage of fertilizer nitrogen in red raspberry"
      document_hash: null
    bibliographic:
      authors: ["Rempel", "Strik", "Righetti"]
      year: 2004
      venue: "JASHS"
      publisher: null
    admission:
      status: "ADMITTED_IN_REPORT"
      validation_basis: "report_source_table_only"
      reason_codes: ["SOURCE_LISTED_IN_REPORT"]
      limitations: ["not_refetched", "metadata_not_cross_verified"]
    retrieval:
      found_via: "source_report"
      retrieved_at: null
      access_path: "report_sources_table"
    lineage:
      independence_root: "S2"
      duplicate_cluster: null
```

Правило:

```text
Source quality не хранится как trust_level.
Допустимость источника и сила evidence relation — разные вещи.
```

---

## 10.1 Document registry, source versions и report spans

В сервисном артефакте надо различать:

```text
Source        = библиографическая/каноническая сущность;
SourceVersion = конкретно полученная версия контента;
Document      = распарсенный локальный/удалённый файл;
ReportSpan    = участок raw_report.md или другого входного документа.
```

Это нужно, потому что один `Source` может иметь несколько версий: PDF, HTML, abstract-only, cached copy, corrected version.

```yaml
document_registry:
  DOC-RAW-MALINA:
    document_type: "raw_report"
    path: "C:/Users/Arhys/Downloads/malina-srednyaya-polosa-agrotehnika-2026-08-25 (1).md"
    content_hash: "sha256:..."
    parser:
      parser_id: "MarkdownLineParser"
      parser_version: "0.1.0"
    trust_boundary: "USER_PROVIDED_CONTENT"
    language: "ru"

source_versions:
  SV-S2-001:
    source_id: "S2"
    version_kind: "report_reference_only"
    retrieval:
      retrieved_at: null
      fetched: false
      found_via: "raw_report_source_table"
    content:
      document_ref: null
      content_hash: null
    limitations:
      - "source metadata present only through raw report"

report_spans:
  RS-POOR-002:
    document_id: "DOC-RAW-MALINA"
    locator:
      section: "§11.3 Нормы питания на субстрате"
      lines: [224, 236]
      char_range: null
    exact_text: "Бедная почва требует в 1,5-2 раза больше питания..."
    content_hash: "sha256:..."
    extracted_entities:
      source_markers: ["S2"]
      quantity_markers: ["1.5-2", "60-100 кг/га"]
```

Правило:

```text
source span из первоисточника и report span из сгенерированного отчёта — разные сущности.
```

---

## 10.2 Claim proposals, assemblies и projections

Сервисный артефакт должен показывать путь от текста к claim-ам, а не только финальные claims.

### ClaimProposal

```yaml
claim_proposals:
  - id: "CP-POOR-002"
    proposition: "На бедной почве предлагается 60-100 кг N/га."
    source_span_ref: "RS-POOR-002"
    proposed_claim_kind: "RECOMMENDATION"
    proposed_scope_id: "SC_POOR_SOIL_RASPBERRY"
    decontextualization:
      added_terms: ["малина", "бедная почва"]
      unresolved_terms: []
      resolution_proposals: []
    proposal_status: "ACCEPTED"
    accepted_as: "C_POOR_002"
    created_by: "ClaimExtractionCapsule/run-001"
```

### ClaimAssembly

Нужен для восстановления исходного предложения, которое распалось на несколько claims.

```yaml
claim_assemblies:
  - id: "CA-HUMATE-001"
    source_span_ref: "RS-HUMATE-001"
    assembly_kind: "sentence_decomposition"
    member_claims:
      - "C_HUMATE_001"
      - "C_HUMATE_002"
      - "C_HUMATE_003"
    member_quantities:
      - "Q034"
    preservation_note: "Исходная фраза содержит категорию, effect size и два механистических утверждения."
```

### ClaimProjection

Проекции не заменяют proposition.

```yaml
claim_projections:
  C_HUMATE_002:
    triplet_view:
      projection_of: "C_HUMATE_002"
      subject: "гуматы"
      predicate: "повышают эффективность"
      object: "удобрения"
      unresolved_fields: ["crop", "soil_type", "source_exact_span"]
    quantity_view:
      projection_of: "C_HUMATE_002"
      quantity_refs: ["Q034"]
```

---

## 11. Quantity record уровня сервиса

```yaml
quantities:
  Q031:
    attached_to: "C_POOR_002"
    semantic: "nitrogen_rate_poor_soil"
    value: null
    lower: 60
    upper: 100
    unit: "kg_N_per_ha"
    normalized:
      lower: 60
      upper: 100
      unit: "kg_N_per_ha"
      unit_system: "agronomy"
    provenance:
      evidence_refs: []
      derivation_ref: "D001"
      source_refs: []
      provenance_state: "DERIVED_WITH_UNSUPPORTED_ASSUMPTION"
    validation:
      status: "FAILED"
      reason_codes:
        - "QUANTITY_DERIVATION_NOT_REPRODUCIBLE"
        - "QUANTITY_ASSUMPTION_UNSUPPORTED"
    policy_refs:
      - policy_key: "quantity.requires_evidence_or_valid_derivation"
        reason_code: "POLICY_QUANTITY_PROVENANCE_REQUIRED"
```

---

## 12. Derivation record уровня сервиса

```yaml
derivations:
  D001:
    output_claim: "C_POOR_002"
    input_claims: ["C_NUTR_001", "C_POOR_001"]
    input_quantities: ["Q010", "Q030"]
    output_quantities: ["Q031"]
    operation: "heuristic_scale_up"
    formula:
      expression: "base_range * multiplier"
      parameters:
        base_range: "Q010"
        multiplier: "Q030"
      expected_output_if_literal: "60-120 kg_N_per_ha"
      report_output: "60-100 kg_N_per_ha"
    implementation:
      implementation_version: "manual-fixture/v0"
      executable_reproduction: false
    states:
      arithmetic_status: "NON_CANONICAL_RANGE_TRANSFORM"
      epistemic_status: "UNJUSTIFIED_ASSUMPTION"
      writer_eligibility: "FORBIDDEN_AS_NORM"
    reason_codes:
      - "RANGE_TRANSFORM_NOT_REPRODUCIBLE"
      - "DEPENDS_ON_UNSUPPORTED_ASSUMPTION"
```

---

## 13. Gap record уровня сервиса

```yaml
gaps:
  G020:
    gap_type: "UNSUPPORTED_ASSUMPTION"
    target_refs: ["C_POOR_001"]
    severity: "high"
    status: "OPEN"
    blocks:
      claims: ["C_POOR_002"]
      recommendations: ["R_POOR_NITROGEN_001"]
      writer_outputs: ["poor_soil_nitrogen_norm"]
    blast_radius:
      downstream_claim_count: 1
      downstream_recommendation_count: 1
      downstream_refs: ["C_POOR_002", "R_POOR_NITROGEN_001"]
    resolution_requirements:
      required_operations:
        - "SEARCH_PRIMARY_OR_GUIDELINE"
        - "VERIFY_MULTIPLIER_OR_REMOVE"
      acceptable_evidence_roles:
        - "agronomic_guideline"
        - "field_trial"
        - "soil_fertility_experiment"
    priority_basis:
      policy_key: "gap_priority.lexicographic.v0"
      rank_factors:
        severity: "high"
        blocks_recommendation: true
        downstream_impact: "medium"
        expected_cost: "medium"
      reason_codes:
        - "HIGH_IMPACT_ASSUMPTION"
        - "BLOCKS_RECOMMENDATION"
```

---

## 14. Conflict record уровня сервиса

```yaml
conflicts:
  CF001:
    conflict_type: "DIAGNOSTIC_COLLAPSE"
    member_refs: ["C_EMERG_001"]
    status: "UNRESOLVED"
    conflict_summary: >-
      В одном разделе перечислены несколько альтернативных причин отсутствия прироста,
      а ниже отсутствие прироста трактуется как истощение.
    observations:
      - evidence_ref: null
        text: "В §15.1 перечислены истощение, засуха, повреждение корней, дефициты и болезни."
      - evidence_ref: null
        text: "В §15.2 отсутствие прироста трактуется как сигнал истощения."
    blocks:
      claims: ["C_EMERG_002"]
      recommendations: ["R_EMERG_FEEDING_001"]
    resolution_requirements:
      - "discriminating_observation"
      - "root_condition_check"
      - "water_status_check"
      - "nutrient_deficiency_evidence"
    reason_codes:
      - "MULTIPLE_DIAGNOSTIC_HYPOTHESES_COLLAPSED_TO_ONE"
```

---

## 15. Validation findings vs events

Validator возвращает finding. Application layer пишет event.

### 15.1 Finding

```yaml
validation_findings:
  - id: "VF003"
    target_ref: "C_POOR_002"
    validator: "DerivationValidator"
    validator_version: "0.1.0"
    finding_type: "DERIVATION_INVALID"
    severity: "high"
    result: "FAIL"
    reason_codes:
      - "DEPENDS_ON_UNSUPPORTED_ASSUMPTION"
      - "RANGE_TRANSFORM_NOT_REPRODUCIBLE"
    evidence_refs: []
    related_refs: ["D001", "C_NUTR_001", "C_POOR_001", "Q031"]
    policy_refs:
      - policy_key: "validation.derivation.requires_reproducible_formula"
```

### 15.2 Event

```yaml
validation_events:
  - id: "VE003"
    event_type: "CLAIM_STATE_CHANGED"
    target_ref: "C_POOR_002"
    caused_by_finding: "VF003"
    previous_state:
      evidence_state: "UNASSESSED"
      writer_eligibility: "UNASSESSED"
    new_state:
      evidence_state: "INSUFFICIENT"
      writer_eligibility: "FORBIDDEN_AS_FACT"
    reducer: "ClaimStateReducer/v0.1.0"
    timestamp: "2026-08-29T12:00:00Z"
```

---

## 16. Capsule run trace

Каждая функция/капсула, которая влияет на артефакт, должна иметь trace.

```yaml
capsule_runs:
  - id: "CAP-CLAIM-001"
    capsule_id: "ClaimExtractionCapsule"
    capsule_version: "0.1.0"
    input_refs:
      - "artifact_manifest.input_artifacts.raw_report"
    output_refs:
      - "$.claim_proposals"
      - "$.claims"
    status: "SUCCEEDED_WITH_WARNINGS"
    metrics:
      claims_proposed: 31
      claims_admitted: 31
      suspect_composite: 0
    reason_codes:
      - "INTERNAL_REPORT_TRACE_ONLY"
    artifacts:
      - path: null
        hash: null
```

Связка для разработки:

```text
function/class -> capsule_run -> output_refs -> validation_findings -> events -> snapshot
```

---

## 17. Research queue с policy trace

```yaml
research_queue:
  - queue_item_id: "RQI001"
    priority_rank: 1
    target_gap: "G020"
    target_refs: ["C_POOR_001", "C_POOR_002"]
    proposed_operation: "SEARCH_PRIMARY_OR_GUIDELINE"
    requested_capabilities:
      - "search.academic"
      - "search.academic_ru"
      - "source.fetch"
    priority_basis:
      policy_key: "gap_priority.lexicographic.v0"
      policy_hash: "sha256:..."
      reason_codes:
        - "HIGH_IMPACT_ASSUMPTION"
        - "BLOCKS_RECOMMENDATION"
      factors:
        severity: "high"
        blocks_writer: true
        blocks_recommendation: true
        downstream_claim_count: 1
        expected_cost_class: "medium"
    created_by: "GapRouter/run-001"
    status: "PROPOSED_NOT_EXECUTED"
```

`priority_rank` — не уверенность, а порядок исполнения по policy.

---

## 18. Writer context уровня сервиса

```yaml
writer_context:
  context_id: "WC-MALINA-001"
  snapshot_id: "GS-MALINA-001"
  generated_by: "WriterContextBuilder/run-001"
  allowed_claims:
    - claim_id: "C_NUTR_001"
      allowed_wording: "В отчёте указано, что в S2 использовался диапазон 40-80 кг N/га."
      citation_refs: ["E010"]
      reason_codes: ["EXPLICIT_SOURCE_REFERENCE", "NUMERIC_RANGE_ATTACHED"]
  qualified_claims:
    - claim_id: "C_CHIT_002"
      required_qualifier: "экстраполяция с земляники на малину"
      forbidden_wordings:
        - "доказано для малины"
        - "установленная норма для малины"
      reason_codes:
        - "SOURCE_CROP_STRAWBERRY"
        - "EXTRAPOLATION_EXPLICIT"
  forbidden_claims:
    - claim_id: "C_POOR_002"
      forbidden_as: ["fact", "norm", "recommendation"]
      blocking_refs: ["G020", "G021", "D001"]
      reason_codes:
        - "DEPENDS_ON_UNSUPPORTED_ASSUMPTION"
        - "RANGE_TRANSFORM_NOT_REPRODUCIBLE"
  blocked_recommendations:
    - recommendation_id: "R_POOR_NITROGEN_001"
      blocked_by: ["G020", "G021"]
```

WriterContext является derived projection из graph + policy. Claim-level `writer_policy_preview` не authority.

---

## 18.1 Recommendation record

Рекомендация не должна быть просто claim-ом с `claim_kind=RECOMMENDATION`, если она попадает в практический вывод. Для Writer-а и validator-а полезен отдельный объект `Recommendation`, связанный с supporting/blocking claims.

```yaml
recommendations:
  R_POOR_NITROGEN_001:
    text: "Использовать 60-100 кг N/га на бедной почве."
    recommendation_type: "agronomic_norm"
    target_scope_id: "SC_POOR_SOIL_RASPBERRY"
    status:
      admission: "ADMITTED"
      support_state: "BLOCKED"
      writer_eligibility: "FORBIDDEN_AS_RECOMMENDATION"
    intended_user_action:
      action: "apply_nitrogen"
      quantity_refs: ["Q031"]
    risk:
      risk_class: "medium"
      possible_harm: ["overfertilization", "winter_hardiness_loss", "leaching"]
    validation_summary:
      justified_by_edges: ["EDGE-JUST-001"]
      blocking_refs: ["G020", "G021", "D001"]
      reason_codes:
        - "RECOMMENDATION_DEPENDS_ON_UNSUPPORTED_ASSUMPTION"
        - "RECOMMENDATION_QUANTITY_DERIVATION_FAILED"
```

Связи:

```yaml
graph_edges:
  - id: "EDGE-JUST-001"
    from: "C_POOR_002"
    to: "R_POOR_NITROGEN_001"
    relation: "JUSTIFIES"
    status: "BLOCKED"
```

Правило:

```text
claim может быть обсуждаемым, но recommendation на его основе может быть запрещена.
```

---

## 18.2 Route decisions

Если артефакт содержит очередь дальнейшего исследования, он должен показывать, почему выбран именно такой путь.

```yaml
route_decisions:
  - id: "RD-G020-001"
    target_refs: ["G020", "C_POOR_001"]
    route_stage: "gap_to_operation"
    selected_routes:
      - "agronomy_guideline_search"
      - "field_trial_search"
    rejected_routes:
      - route_id: "general_web_search"
        reason_codes: ["LOWER_PRIORITY_THAN_PRIMARY_OR_GUIDELINE"]
    requested_capabilities:
      - "search.academic"
      - "search.academic_ru"
      - "source.fetch"
    decision_basis:
      policy_key: "routing.gap.unsupported_assumption"
      signals:
        - "gap_type=UNSUPPORTED_ASSUMPTION"
        - "blocks_recommendation=true"
        - "domain=agronomy"
    decided_by:
      component: "GapRouter"
      version: "0.1.0"
```

Router создаёт route decision и operation proposal, но не выполняет поиск.

---

## 18.3 Structural risk record

Structural risk — отдельная derived projection. Она не доказывает ложность claim-а, а показывает, где исследование хрупкое.

```yaml
structural_risk:
  high_fanout_nodes:
    - node_ref: "C_WOOD_002"
      risk_type: "WEAK_BRIDGE_HIGH_FANOUT"
      downstream:
        claims: ["C_WOOD_003", "C_WOOD_004", "C_WOOD_005"]
        recommendations: []
      weak_edges:
        - "EDGE-GEN-101-102"
      reason_codes:
        - "HABITAT_TO_EVOLUTIONARY_NICHE_LEAP"
        - "MULTIPLE_DOWNSTREAM_CLAIMS_FROM_WEAK_EDGE"
      suggested_queue_items: ["RQI005"]
  blocked_writer_zones:
    - zone_id: "emergency_diagnosis_and_treatment"
      blocked_by: ["CF001", "G060", "G061"]
```

---

## 19. Service summary

Все counts должны быть derived.

```yaml
service_summary:
  generated_from:
    claims_path: "$.claims"
    gaps_path: "$.gaps"
    conflicts_path: "$.conflicts"
    graph_edges_path: "$.graph_edges"
  counts_are_derived: true
  counts:
    claims_total: 31
    allowed_claims: 7
    qualified_claims: 4
    forbidden_claims: 12
    open_gaps: 21
    conflicts: 1
  high_risk_zones:
    - zone_id: "poor_soil_nutrition"
      blocking_gaps: ["G020", "G021", "G022", "G023"]
      reason_codes: ["HIGH_IMPACT_ASSUMPTION", "MISSING_NUMERIC_PROVENANCE"]
  machine_invariants_demonstrated:
    - "source_is_not_evidence"
    - "number_requires_quantity_object"
    - "unsupported_is_not_false"
    - "scope_shift_creates_extrapolation"
    - "recommendation_can_be_blocked_by_upstream_gap"
```

---

## 20. Audit trail

```yaml
audit_trail:
  event_log_ref:
    path: "events.jsonl"
    hash: "sha256:..."
  service_log_ref:
    path: "service.log.jsonl"
    hash: "sha256:..."
  operation_log_ref:
    path: "operations.jsonl"
    hash: "sha256:..."
  replay:
    replay_supported: true
    replay_command: "researcher-core replay --run RUN-MALINA-001 --snapshot GS-MALINA-001"
    expected_snapshot_hash: "sha256:..."
  known_limitations:
    - "fixture uses internal report trace only"
    - "original S1-S17 not externally refetched"
```

---

## 21. Function-to-artifact map

Этот раздел нужен разработчикам: каждое поле артефакта должно иметь владельца.

| Функция / компонент | Пишет / строит | Не имеет права делать |
|---|---|---|
| `IngestCapsule` | `source_report`, `document_registry`, `report_spans` | создавать final claims |
| `ClaimExtractionCapsule` | `claim_proposals`, proposal metadata | менять graph напрямую |
| `ClaimRegistry` | `claims`, `graph_edges`, `events` | ходить в сеть |
| `QuantityExtractionCapsule` | `quantity proposals` | объявлять claim supported |
| `QuantityRegistry/Validator` | `quantities`, `validation_findings` | писать prose |
| `SourceAdmissionValidator` | source admission findings/events | решать support claim-а |
| `EvidenceAdmissionValidator` | evidence admission findings/events | оценивать весь source глобально |
| `RelationValidator` | support/contradiction edge findings | создавать source |
| `GapBuilder` | `gaps` | выполнять поиск |
| `ConflictBuilder` | `conflicts` | затирать статусы claims |
| `StructuralRiskAnalyzer` | `structural_risk`, priority factors | утверждать истинность |
| `GapRouter/SearchRouter` | `research_queue` proposals | выполнять operations |
| `Scheduler` | `operations`, `capsule_runs` | менять claim status напрямую |
| `WriterContextBuilder` | `writer_context` | добавлять новые facts |
| `ServiceArtifactBuilder` | `service_summary`, export snapshot | исправлять graph |

---

## 22. Validation для самого сервисного артефакта

Перед принятием fixture/service artifact validator должен проверить:

```text
каждый source_ref существует;
каждый evidence ref существует;
каждый graph edge endpoint существует;
нет authoritative links внутри claim;
каждый quantity attached_to существует;
каждый gap target существует;
каждый conflict member существует;
каждый writer_context claim существует;
каждый forbidden claim имеет reason_code;
каждый research_queue item имеет priority_basis.policy_key;
counts_are_derived=true если counts присутствуют;
artifact_manifest содержит policy_hash или явно null с reason;
validation_events ссылаются на validation_findings или имеют legacy_reason;
source_refs всегда массивы, не строка "S1,S7";
evidence имеет locator + exact_text или explicit_missing_reason;
```

---

## 22.1 Node refs и namespace validation

Чтобы validator не гадал, что такое `C001` или `S2`, все ссылки SHOULD нормализоваться в typed refs.

Допустимые namespace prefix:

```text
RQ  ResearchQuestion
RN  ResearchNode
CP  ClaimProposal
C   Claim
Q   Quantity
S   Source
SV  SourceVersion
DOC Document
RS  ReportSpan
E   Evidence
D   Derivation
A   Assumption
G   Gap
CF  Conflict
R   Recommendation
EDGE GraphEdge
VF  ValidationFinding
VE  ValidationEvent
CAP CapsuleRun
RD  RouteDecision
RQI ResearchQueueItem
WC  WriterContext
GS  GraphSnapshot
```

В JSON/YAML можно хранить короткие ID, но schema validator должен знать namespace каждого поля:

```yaml
target_refs:
  items_allowed_namespaces: ["C", "Q", "A", "R"]
```

Запрещено:

```text
один и тот же ID в разных namespace без префикса;
строки вида "S1,S7";
ссылки на несуществующие или quarantined entities без явного allow_quarantined=true.
```

---

## 22.2 Redaction и уровни раскрытия

Service artifact может содержать copyrighted text, personal data, API traces или raw model output. Поэтому вводятся уровни экспорта.

```yaml
export_policy:
  disclosure_level: "internal_full | developer_debug | shareable_redacted | public_summary"
  redaction:
    redact_raw_model_outputs: true
    redact_personal_data: true
    redact_full_copyrighted_spans: true
    max_quoted_chars_public: 500
  hash_preservation:
    keep_content_hashes: true
    keep_locator_without_text: true
```

Правило:

```text
internal artifact может хранить exact_text;
shareable artifact может заменить exact_text на hash + locator + короткую цитату.
```

Writer и validator должны явно знать, с каким disclosure level работают.

---

## 22.3 Schema evolution

Сервисный артефакт является публичным contract-ом для разработки, поэтому нужна политика версий.

```yaml
schema:
  schema_version: "research-service-artifact/0.2"
  compatible_readers:
    - "0.2"
  migrations_available:
    - from: "0.1"
      to: "0.2"
      migration: "migrations/service_artifact_0_1_to_0_2.py"
```

Правила:

```text
patch version может добавлять optional fields;
minor version может добавлять required fields только с migrator;
major version может ломать контракт только через ADR;
старый fixture не переписывается молча — создаётся migrated copy.
```

---

## 22.4 Golden artifact tests

Для каждого fixture нужны три класса тестов.

### Schema tests

```text
artifact matches JSON Schema/Pydantic model;
all refs resolve;
no forbidden authoritative links inside claims;
all statuses belong to allowed vocabularies;
policy refs resolve.
```

### Semantic invariant tests

```text
source is not evidence;
summary is not evidence;
quantity without provenance blocks numeric fact wording;
recommendation blocked if upstream support is blocked;
scope shift cannot silently become direct support;
unsupported assumption creates gap;
counts are derived from authoritative sections.
```

### Replay/projection tests

```text
events rebuild same materialized states;
graph edges rebuild computed_links_preview;
writer_context can be rebuilt from graph + policy;
service_summary can be rebuilt from graph + writer_context;
artifact hash stable under canonical JSON serialization.
```

---

## 23. Как использовать malina fixture

`malina_research_service_fixture.yaml` надо привести к этой схеме постепенно:

1. Добавить `artifact_manifest` и `policy`.
2. Разделить `claim_type` на `claim_kind` и `origin_type`.
3. Разделить `status` на `states.*`.
4. Убрать authoritative `depends_on`, `derived_from`, `gaps`, `conflicts` из claims.
5. Перенести все связи в `graph_edges`.
6. Расширить `evidence_spans` до locator/exact_text/context/hash.
7. Сделать все `source_refs` массивами.
8. Расширить `source_registry.identity`.
9. Добавить policy trace в `research_queue`.
10. Сделать `service_summary.counts_are_derived=true`.

---

## 23.1 Malina fixture v0.2 — целевой service skeleton

Ниже не полный fixture, а эталон формы для одного проблемного блока. По нему удобно писать функции ядра.

```yaml
schema_version: "research-service-artifact/0.2"
artifact_type: "research_service_snapshot"
artifact_id: "RSA-MALINA-001"
fixture_id: "MALINA-2026-08-25-FIXTURE-001"

artifact_manifest:
  run_id: "RUN-MALINA-001"
  graph_snapshot: {id: "GS-MALINA-001", revision: 1, hash: "sha256:..."}
  policy_snapshot: {policy_id: "research_policy_fixture_malina_v0", policy_version: "0.1.0", policy_hash: "sha256:..."}
  input_artifacts:
    raw_report:
      path: "C:/Users/Arhys/Downloads/malina-srednyaya-polosa-agrotehnika-2026-08-25 (1).md"
      content_hash: "sha256:..."

policy:
  validation_mode: "internal_report_trace_only"
  external_verification: false
  note: "Проверяется трассировка raw report, а не истинность S1-S17."

document_registry:
  DOC-RAW-MALINA:
    document_type: "raw_report"
    content_hash: "sha256:..."
    trust_boundary: "USER_PROVIDED_CONTENT"

source_registry:
  S2:
    source_type: "scientific_article"
    title: "Rempel, Strik, Righetti (2004), Uptake, Partitioning, and Storage of Fertilizer Nitrogen in Red Raspberry"
    identity:
      canonical_url: "https://journals.ashs.org/downloadpdf/journals/jashs/129/3/article-p439.pdf"
      doi: null
      document_hash: null
    admission:
      status: "ADMITTED_IN_REPORT"
      limitations: ["not_refetched", "metadata_not_cross_verified"]

report_spans:
  RS-NUTR-001:
    document_id: "DOC-RAW-MALINA"
    locator: {section: "§4.1", lines: [96, 100]}
    exact_text: "...40-80 кг N/га..."
    content_hash: "sha256:..."
  RS-POOR-002:
    document_id: "DOC-RAW-MALINA"
    locator: {section: "§11.3", lines: [224, 236]}
    exact_text: "Бедная почва требует в 1,5-2 раза больше питания... 60-100 кг/га..."
    content_hash: "sha256:..."

claim_proposals:
  - id: "CP-NUTR-001"
    proposition: "В источнике S2 использовался диапазон азота 40-80 кг N/га."
    source_span_ref: "RS-NUTR-001"
    proposal_status: "ACCEPTED"
    accepted_as: "C_NUTR_001"
  - id: "CP-POOR-001"
    proposition: "Бедная почва требует в 1.5-2 раза больше питания, чем окультуренная."
    source_span_ref: "RS-POOR-002"
    proposal_status: "ACCEPTED"
    accepted_as: "C_POOR_001"
  - id: "CP-POOR-002"
    proposition: "На бедной почве предлагается 60-100 кг N/га."
    source_span_ref: "RS-POOR-002"
    proposal_status: "ACCEPTED"
    accepted_as: "C_POOR_002"

claims:
  - id: "C_NUTR_001"
    revision: 1
    proposition: "В источнике S2 использовался диапазон азота 40-80 кг N/га."
    claim_kind: "QUANTITATIVE"
    origin_type: "REPORT_SOURCE_TRACE"
    scope_id: "SC_RASPBERRY_GENERAL"
    source_span_ref: "RS-NUTR-001"
    states:
      verifiability: "VERIFIABLE"
      admission: "ADMITTED"
      evidence_state: "SUPPORTED_IN_REPORT"
      derivation_state: "NOT_DERIVED"
      extrapolation_state: "NO_EXTRAPOLATION"
      conflict_state: "NO_DIRECT_CONFLICT"
      gap_state: "NO_OPEN_GAPS"
      writer_eligibility: "ALLOWED"
  - id: "C_POOR_001"
    revision: 1
    proposition: "Бедная почва требует в 1.5-2 раза больше питания, чем окультуренная."
    claim_kind: "ASSUMPTION"
    origin_type: "REPORT_ASSERTION"
    scope_id: "SC_POOR_SOIL_RASPBERRY"
    source_span_ref: "RS-POOR-002"
    states:
      verifiability: "VERIFIABLE"
      admission: "ADMITTED"
      evidence_state: "INSUFFICIENT"
      derivation_state: "NOT_DERIVED"
      extrapolation_state: "NO_EXTRAPOLATION"
      conflict_state: "NO_DIRECT_CONFLICT"
      gap_state: "OPEN_BLOCKING_GAPS"
      writer_eligibility: "FORBIDDEN_AS_FACT"
  - id: "C_POOR_002"
    revision: 1
    proposition: "На бедной почве предлагается 60-100 кг N/га."
    claim_kind: "RECOMMENDATION"
    origin_type: "REPORT_INFERENCE"
    scope_id: "SC_POOR_SOIL_RASPBERRY"
    source_span_ref: "RS-POOR-002"
    states:
      verifiability: "VERIFIABLE"
      admission: "ADMITTED"
      evidence_state: "INSUFFICIENT"
      derivation_state: "DERIVED_WITH_UNJUSTIFIED_ASSUMPTION"
      extrapolation_state: "EXPLICIT_EXTRAPOLATION"
      conflict_state: "NO_DIRECT_CONFLICT"
      gap_state: "OPEN_BLOCKING_GAPS"
      writer_eligibility: "FORBIDDEN_AS_RECOMMENDATION"

quantities:
  Q010:
    attached_to: "C_NUTR_001"
    semantic: "nitrogen_rate"
    lower: 40
    upper: 80
    unit: "kg_N_per_ha"
    provenance: {evidence_refs: ["E010"], provenance_state: "REPORT_SPAN"}
  Q030:
    attached_to: "C_POOR_001"
    semantic: "nutrition_multiplier"
    lower: 1.5
    upper: 2.0
    unit: "fold"
    provenance: {evidence_refs: [], provenance_state: "MISSING_DIRECT_EVIDENCE"}
  Q031:
    attached_to: "C_POOR_002"
    semantic: "nitrogen_rate_poor_soil"
    lower: 60
    upper: 100
    unit: "kg_N_per_ha"
    provenance: {derivation_ref: "D001", provenance_state: "DERIVED_WITH_UNSUPPORTED_ASSUMPTION"}

evidence_spans:
  E010:
    source_refs: ["S2"]
    source_version_id: "SV-S2-001"
    locator: {locator_type: "report_span", report_file: "malina...md", section: "§4.1", lines: [96, 100]}
    exact_text: "...40-80 кг N/га..."
    content_hash: "sha256:..."
    admission: {status: "ADMITTED", mode: "INTERNAL_REPORT_SPAN_ONLY"}

derivations:
  D001:
    output_claim: "C_POOR_002"
    input_claims: ["C_NUTR_001", "C_POOR_001"]
    input_quantities: ["Q010", "Q030"]
    output_quantities: ["Q031"]
    formula:
      expression: "base_range * multiplier"
      expected_output_if_literal: "60-120 kg_N_per_ha"
      report_output: "60-100 kg_N_per_ha"
    states:
      arithmetic_status: "NON_CANONICAL_RANGE_TRANSFORM"
      epistemic_status: "UNJUSTIFIED_ASSUMPTION"

graph_edges:
  - {id: "EDGE-SUP-010", from: "E010", to: "C_NUTR_001", relation: "SUPPORTS", status: "VALID_IN_REPORT"}
  - {id: "EDGE-DER-001", from: "C_NUTR_001", to: "C_POOR_002", relation: "DERIVED_FROM", status: "VALID_STRUCTURE_ONLY", metadata: {derivation_id: "D001"}}
  - {id: "EDGE-ASM-001", from: "C_POOR_001", to: "C_POOR_002", relation: "ASSUMES", status: "WEAK"}
  - {id: "EDGE-BLK-001", from: "G020", to: "C_POOR_002", relation: "BLOCKS", status: "ACTIVE"}

gaps:
  G020:
    gap_type: "UNSUPPORTED_ASSUMPTION"
    target_refs: ["C_POOR_001"]
    severity: "high"
    status: "OPEN"
    blocks: {claims: ["C_POOR_002"], recommendations: ["R_POOR_NITROGEN_001"]}
  G021:
    gap_type: "DERIVATION_NOT_REPRODUCIBLE"
    target_refs: ["D001", "Q031"]
    severity: "high"
    status: "OPEN"

writer_context:
  allowed_claims:
    - {claim_id: "C_NUTR_001", citation_refs: ["E010"]}
  forbidden_claims:
    - {claim_id: "C_POOR_002", blocking_refs: ["G020", "G021", "D001"]}

service_summary:
  generated_from: {claims_path: "$.claims", gaps_path: "$.gaps", graph_edges_path: "$.graph_edges"}
  counts_are_derived: true
```

---

## 23.2 Минимум vs service level

Чтобы не завысить R0, различаем уровни полноты.

| Уровень | Назначение | Что обязательно |
|---|---|---|
| `MINIMAL_FIXTURE` | ранние unit/contract tests | ids, claims, quantities, edges, gaps, writer_context без полного locator-а |
| `SERVICE_DEBUG` | разработка ядра | manifest, policy, exact_text, locators, findings/events, capsule_runs, route_decisions |
| `AUDIT_READY` | воспроизводимый run | hashes, source_versions, event log refs, replay command, redaction policy |
| `SHAREABLE_REDACTED` | передача наружу | locator/hash сохраняются, copyrighted/personal exact_text может быть скрыт |

R0 может начать с `MINIMAL_FIXTURE`, но эталонная цель для разработки ядра — `SERVICE_DEBUG`.

---

## 24. Definition of Done

Сервисный артефакт готов как эталон разработки, если:

```text
по каждому полю понятно, какой компонент его создаёт;
по каждому решению понятно, какая policy/reason_code его породила;
каждая фраза writer-а может быть трассирована до claim/evidence/source или gap/assumption;
нет второго источника истины для graph links;
числа представлены Quantity, а не только строками в claims;
derived/extrapolation/support/block не смешаны в одном status;
все counts derived;
каждый service artifact replayable до snapshot hash;
fixture validator может механически найти ошибки схемы.
```
