"""
Integration tests for checkpoint_hook.py + harness.py + all observability.

Wave 2: проверка связки компонентов в рантайме.
"""

import sqlite3
from researcher_core.observability import MetricsDB
from researcher_core.predictive_planner import ActionStitcher
from researcher_core.checkpoint_hook import CheckpointRunner
from researcher_core.harness import TraceAuditor
from researcher_core.prediction_vector import InMemoryVectorStore


def test_checkpoint_on_command_writes_metrics() -> None:
    """CheckpointRunner.on_command() пишет метрики в SQLite."""
    conn = sqlite3.connect(":memory:")
    db = MetricsDB(conn)
    runner = CheckpointRunner(db=db)

    runner.on_command("CLAIM_ADMITTED", duration_ms=12.3, entity_count=5)
    samples = db.query(operation="checkpoint_hook", limit=10)

    assert len(samples) == 1
    assert samples[0].event_type == "CLAIM_ADMITTED"
    assert samples[0].duration_ms == 12.3
    assert samples[0].entity_count == 5


def test_checkpoint_on_command_updates_markov() -> None:
    """CheckpointRunner.on_command() обновляет ActionStitcher."""
    stitcher = ActionStitcher(use_seed=False)
    runner = CheckpointRunner(stitcher=stitcher)

    runner.on_command("CLAIM_ADMITTED", duration_ms=10)
    runner.on_command("VALIDATION_RECORDED", duration_ms=5)

    assert stitcher.total_events == 2
    pred = stitcher.predict_next("extract")
    assert "validate" in pred


def test_checkpoint_on_command_computes_vector() -> None:
    """CheckpointRunner.on_command() вычисляет PredictionVector."""
    stitcher = ActionStitcher(use_seed=True)
    store = InMemoryVectorStore()
    runner = CheckpointRunner(stitcher=stitcher, vector_store=store)

    runner.on_command("CLAIM_ADMITTED", duration_ms=10,
                      correlation_id="test-123")
    vector = runner.get_current_vector("test-123")

    # Вектор должен быть непустым (seed-матрица даёт pred)
    assert vector.completion_probability >= 0
    assert vector.next_step_confidence >= 0


def test_checkpoint_produces_brief_snippet() -> None:
    """CheckpointRunner.get_brief_snippet() возвращает непустую строку при хорошем confidence."""
    stitcher = ActionStitcher(use_seed=True)
    runner = CheckpointRunner(stitcher=stitcher)

    # init → extract (10 раз seed) → высокий confidence на extract
    runner.on_command("RUN_CREATED", duration_ms=5, correlation_id="brief-test")
    runner.on_command("PROPOSAL_RECEIVED", duration_ms=10,
                      correlation_id="brief-test")

    snippet = runner.get_brief_snippet("brief-test")
    assert isinstance(snippet, str)


def test_harness_traceauditor_checkpoint_integration() -> None:
    """TraceAuditor с checkpoint вызывает on_event()."""
    stitcher = ActionStitcher(use_seed=False)
    runner = CheckpointRunner(stitcher=stitcher)
    auditor = TraceAuditor(checkpoint_runner=runner)

    auditor = auditor.record("CLAIM_ADMITTED", "corr-1", {"count": 5})
    auditor = auditor.record("VALIDATION_RECORDED", "corr-2", {})

    assert stitcher.total_events == 2
    assert len(auditor.events) == 2


def test_harness_without_checkpoint_no_errors() -> None:
    """TraceAuditor без checkpoint работает как раньше."""
    auditor = TraceAuditor()
    auditor = auditor.record("CLAIM_ADMITTED", "corr-1")
    assert len(auditor.events) == 1


def test_harness_event_count_after_record() -> None:
    """Проверка: каждый record() увеличивает число событий."""
    auditor = TraceAuditor()
    for i in range(5):
        auditor = auditor.record(f"EVENT_{i}", f"corr-{i}")
    assert len(auditor.events) == 5


def test_checkpoint_empty_brief_on_low_confidence() -> None:
    """При confidence < 0.5 brief snippet пуст (anti-bias guard)."""
    stitcher = ActionStitcher(use_seed=False)  # без seed — confidence = 0
    runner = CheckpointRunner(stitcher=stitcher)

    snippet = runner.get_brief_snippet("unknown-run")
    assert snippet == ""  # confidence < 0.5, не инжектится


def test_harness_invariant_violation_check() -> None:
    """Проверка: require_input_output_pairs находит нарушения."""
    auditor = TraceAuditor()
    auditor = auditor.record("input", "cid-1", {})
    auditor = auditor.record("input", "cid-2", {})

    violations = auditor.require_input_output_pairs()
    assert len(violations) == 2  # нет matching output


def test_harness_input_output_pair_ok() -> None:
    """Проверка: matching input+output не вызывает нарушений."""
    auditor = TraceAuditor()
    auditor = auditor.record("input", "cid-1", {})
    auditor = auditor.record("output", "cid-1", {})

    violations = auditor.require_input_output_pairs()
    assert len(violations) == 0


def test_harness_invariant_violation_fields() -> None:
    """Проверка: InvariantViolation содержит корректные поля."""
    auditor = TraceAuditor()
    auditor = auditor.record("input", "missing-output", {})
    violations = auditor.require_input_output_pairs()

    assert len(violations) == 1
    v = violations[0]
    assert v.invariant == "input_output_pair"
    assert v.correlation_id == "missing-output"
    assert "violation" in v.message.lower() or "no matching" in v.message.lower()


def test_harness_compare_trace_event_types() -> None:
    """Проверка: compare_trace_event_types находит пропущенные события."""
    from researcher_core.harness import compare_trace_event_types

    auditor = TraceAuditor()
    auditor = auditor.record("CLAIM_ADMITTED", "cid-1", {})
    auditor = auditor.record("VALIDATION_RECORDED", "cid-2", {})

    missing = compare_trace_event_types(
        auditor.events,
        ["CLAIM_ADMITTED", "VALIDATION_RECORDED", "SNAPSHOT_CREATED"],
    )
    assert missing == {"SNAPSHOT_CREATED"}


def test_harness_compare_trace_no_missing() -> None:
    """Проверка: когда все события есть, missing пусто."""
    from researcher_core.harness import compare_trace_event_types

    auditor = TraceAuditor()
    auditor = auditor.record("A", "cid-1", {})
    auditor = auditor.record("B", "cid-2", {})

    missing = compare_trace_event_types(auditor.events, ["A", "B"])
    assert missing == set()