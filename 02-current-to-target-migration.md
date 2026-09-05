# Переход от текущего researcher к новому ядру

## 1. Исходное состояние

Текущий актуальный контур:

```text
research-orchestrator
-> claim-parser
-> source-fetcher
-> fact-checker
-> tribunal-judge
-> synthesizer
```

Задуманный deterministic pipeline дополнительно содержит `numeric_comparator.py`, `merge_numeric.py`, `evidence_contract.py`, `post_processor.py`, `justification_check.py`, `escalation.py` и runner. На текущей Windows-машине runtime отсутствует, часть agent-файлов содержит Linux paths. Старый `researcher.md` отключён, но полезен как generator подробного prose.

Главный блокер — не отсутствие skills или агентов, а отсутствие исполнимого stateful runtime.

## 2. Что сохраняется

- `research-orchestrator` как внешний coordinator/UI-facing shell;
- `claim-parser`, `source-fetcher`, `fact-checker`, `tribunal-judge`, `synthesizer` как сменяемые semantic executors;
- подробный `raw_report.md`;
- существующие research skills;
- идея numeric, evidence, post-processing и escalation stages;
- audit artifacts и ограничение итераций.

## 3. Что перестаёт быть authoritative

- `verdicts_final.json`;
- LLM verdict;
- финальный Markdown;
- локальные файлы subagent как скрытое состояние;
- порядок шагов, описанный только prompt-ом.

Authoritative state переносится в `GraphRepository`, `EventStore`, `ResearchState` и immutable snapshots.

## 4. Карта адаптации

| Текущий блок | Новая роль | Ограничение |
|---|---|---|
| `research-orchestrator` | вызывает `RunController` | не ведёт state вручную |
| `researcher.md` | raw report producer | результат только вход в extraction |
| `claim-parser` | `ExtractorAdapter` | возвращает proposals |
| `source-fetcher` | search/fetch adapter | возвращает candidates/content |
| `fact-checker` | LLM semantic signal | не меняет status |
| `numeric_comparator.py` | numeric adapter/validator helper | pure typed input/output |
| `evidence_contract.py` | admission validator candidate | перенос правил в core |
| `post_processor.py` | projection/normalizer | не источник истины |
| `justification_check.py` | validator | reason codes вместо prose verdict |
| `escalation.py` | escalation policy | создаёт TribunalCase |
| `tribunal-judge` | tribunal executor | proposed patch, не verdict commit |
| `synthesizer` | Writer | только WriterContext |

## 5. Strangler migration

Миграция идёт рядом с рабочими блоками.

### Этап A: capture

Новый runner запускает существующий блок через adapter и сохраняет raw input/output, version, timestamps и exit status. Поведение пока не меняется.

### Этап B: validate

Output legacy-блока проверяется новой JSON Schema. Невалидный output попадает в quarantine, но не в graph.

### Этап C: shadow projection

Новый core строит claim graph параллельно старому verdict pipeline. Пользовательский результат ещё может давать старый pipeline; расхождения измеряются.

### Этап D: authority switch

WriterContext начинает строиться из нового snapshot. Legacy verdict используется только как signal/proposal.

### Этап E: retirement

Legacy stage удаляется после прохождения contract/golden tests новым модулем и периода сравнения.

## 6. Windows/Linux нейтрализация

- Paths передаются как `Path`, а в JSON — как URI или workspace-relative POSIX path.
- Никаких `/tmp`, `/home/...`, `C:\...` в domain contracts.
- Temporary directories создаёт runtime.
- Subprocess adapter получает explicit cwd и env allowlist.
- Text encoding всегда UTF-8.
- Shell scripts не являются единственным entry point; canonical entry point — Python CLI.

## 7. Legacy adapter

```python
class HermesLegacyAdapter:
    descriptor: AdapterDescriptor

    async def execute(self, request: LegacyRequest, ctx: ExecutionContext) -> LegacyResult:
        # serialize input
        # run bounded subprocess
        # capture stdout/stderr/exit code
        # parse and validate output
        # return observation
        ...
```

Adapter MUST задавать timeout, max output, schema version, executable hash, idempotency behavior и disable behavior. Он MUST NOT получать write-доступ к SQLite.

## 8. Первая миграционная цель

Не переносить весь pipeline. Первый slice:

```text
raw_report fixture
-> claim-parser adapter или deterministic splitter
-> ProposalBatch
-> ClaimRegistry
-> SQLite
-> Atomicity/Numeric validators
-> validation_report.json
```

После его стабилизации добавляется LocalCorpus source/evidence loop.

## 9. Критерий удаления старого пути

Старый компонент удаляется только когда:

1. новый контракт покрывает используемые входы;
2. golden fixtures дают не хуже полноту;
3. failure modes наблюдаемы;
4. есть rollback к предыдущему release;
5. нет прямых consumers старого artifact;
6. решение записано в ADR/changelog.

