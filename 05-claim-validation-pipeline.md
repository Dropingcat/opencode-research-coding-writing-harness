# Claim graph и validation pipeline

## 1. Главный поток

```text
raw text/report/source
-> ClaimProposal + QuantityProposal + EdgeProposal
-> normalize
-> atomicity/admission
-> GraphTransaction
-> Claim/Quantity/Edge
-> deterministic validators
-> Gap/Conflict/StructuralRisk
-> targeted ResearchOperation
-> graph update
-> Snapshot
-> WriterContext
```

## 2. Claim lifecycle

```text
PROPOSAL
-> ADMITTED/OPEN
-> SUPPORTED | PARTIALLY_SUPPORTED | CONTRADICTED
-> STALE при изменении основания
-> OPEN после invalidation
-> SUPERSEDED при замене смысла
```

`REJECTED` означает провал admission, а не отсутствие доказательств. Claim без evidence остаётся `OPEN`.

## 3. Source lifecycle

`SourceCandidate -> identity resolution -> dedup -> SourceAdmission -> Source`.

Admission проверяет identity, author/date, source type, correction/retraction, duplicate и accessibility. Source quality не присваивается одним trust score.

## 4. Evidence lifecycle

`SourceContent -> EvidenceCandidate -> span/location check -> Evidence -> relation proposal -> relation validation`.

Evidence MUST иметь воспроизводимый location и content hash. Весь документ или URL без span не допускается.

## 5. Quantity lifecycle

`number -> QuantityProposal -> semantic -> unit normalization -> provenance -> NumericValidator`.

Проверяются:

- число, диапазон и границы;
- единица и размерность;
- denominator для процентов;
- relative vs absolute change;
- local evidence provenance;
- вычисление и rounding;
- scope числа.

## 6. Scope

Core хранит domain + typed dimensions. Domain plugin регистрирует schemas и compare policy. Сравнение возвращает не score, а `MATCH`, `PARTIAL`, `MAJOR_SHIFT`, `DISJOINT`, `UNKNOWN` и delta.

## 7. Validators

Каждый validator мал, versioned и side-effect free. Он получает snapshot/subgraph и возвращает `ValidationResult[]`.

Обязательные компоненты:

- SourceAdmission;
- EvidenceAdmission;
- Atomicity;
- EvidenceClaimRelation;
- Numeric;
- Scope;
- Derivation;
- Edge;
- GraphCycle;
- GapBuilder;
- ConflictBuilder;
- StructuralRiskAnalyzer;
- RecommendationGate;
- WriterEligibility.

Один гигантский validator запрещён.

## 8. Reason codes

Reason code — стабильный machine API. Текст сообщения локализуем и не используется в control flow. Новый reason code добавляется вместе с тестом и документацией.

## 9. Gap

Gap создаётся только с target, severity, blocking impact и resolution requirements. Пример:

```yaml
gap_type: numeric_provenance_missing
target_ids: [QTY_...]
severity: high
blocks: [REC_...]
resolution_requirements:
  - evidence_span_with_same_metric_and_scope
```

## 10. Conflict

Конфликт хранится отдельно. Два claim могут быть поддержанными в разных scopes и одновременно входить в unresolved conflict. Writer policy обязана показать ограничение или исключить зависимую рекомендацию.

## 11. Structural risk

Analyzer вычисляет fan-out, weak bridge, unsupported assumption depth и число заблокированных recommendations. Priority считается кодом из сохранённых факторов; итоговый score не заменяет факты.

## 12. Recommendation gate

Рекомендация требует поддержанного benefit path, рассмотренных risk claims, выполненных prerequisites и совпадающего target scope. Descriptive claim сам по себе не даёт права на action.

## 13. Writer eligibility

- `ALLOWED` — допустим в заявленном scope;
- `QUALIFIED` — только с заданной оговоркой;
- `FORBIDDEN` — не передаётся writer как content.

Post-write auditor проверяет новые фактические утверждения, числа, citations и forbidden IDs.

## 14. Golden cases

### Synthetic

Метод X даёт +12% на `n=24`, но не даёт значимого эффекта на `n=500`. Ожидаются scope conflict и gap общей применимости.

### Malina

- бедная почва: арифметика отдельно от weak assumption;
- гуматы: claim отдельно от диапазона 15–30%;
- гнилая древесина: weak bridge с большим fan-out;
- перенос клубника → малина: extrapolation edge;
- сорта: regional evidence gaps.

