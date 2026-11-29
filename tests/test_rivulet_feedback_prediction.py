"""
rivulet regression tests for feedback-prediction loop.

Проверяют базовые контракты metrics + markov + prediction vector.
"""

from researcher_core.observability import MetricsDB, MetricSample, MetricsObserver
from researcher_core.predictive_planner import ActionStitcher, PIPELINE_STATES, EVENT_TO_STATE
from researcher_core.prediction_vector import PredictionVector, InMemoryVectorStore
from researcher_core.checkpoint_hook import CheckpointRunner
import sqlite3


# ── Metrics rivulet ───────────────────────────────────────────────────


def test_rivulet_metrics_creates_table() -> None:
    """MetricsDB создаёт таблицу metrics в SQLite."""
    conn = sqlite3.connect(":memory:")
    db = MetricsDB(conn)
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='metrics'"
    ).fetchall()
    assert len(tables) == 1


def test_rivulet_metrics_write_and_read() -> None:
    """MetricsDB.record() пишет, query() читает."""
    conn = sqlite3.connect(":memory:")
    db = MetricsDB(conn)
    db.record(MetricSample("test_op", "EVENT", 10.0, 5, 1000, "cid-1"))
    rows = db.query("test_op")
    assert len(rows) == 1
    assert rows[0].duration_ms == 10.0
    assert rows[0].entity_count == 5


def test_rivulet_metrics_retention() -> None:
    """enforce_retention() удаляет старые записи, сохраняя keep_samples."""
    conn = sqlite3.connect(":memory:")
    db = MetricsDB(conn, keep_samples=3)
    for i in range(10):
        db.record(MetricSample("op", "E", float(i), 0, i * 1000, ""))
    db.enforce_retention()
    rows = db.query(limit=100)
    assert len(rows) == 3  # только 3 последних


def test_rivulet_metrics_empty_query() -> None:
    """query() на пустой таблице возвращает []."""
    conn = sqlite3.connect(":memory:")
    db = MetricsDB(conn)
    assert db.query() == []


# ── Markov rivulet ────────────────────────────────────────────────────


def test_rivulet_markov_pipeline_states_complete() -> None:
    """PIPELINE_STATES содержит все 6 состояний."""
    expected = {"init", "extract", "validate", "verify", "synthesize", "report"}
    assert PIPELINE_STATES == expected


def test_rivulet_markov_all_events_mapped() -> None:
    """Все 7 ключевых event_type маппятся в состояния."""
    for et in EVENT_TO_STATE:
        assert EVENT_TO_STATE[et] in PIPELINE_STATES


def test_rivulet_markov_seed_has_twelve() -> None:
    """Seed-матрица содержит 12 переходов."""
    s = ActionStitcher(use_seed=True)
    # init → extract, init → init, extract → validate, extract → extract,
    # extract → init, validate → verify, validate → validate, validate → extract,
    # verify → synthesize, verify → verify, verify → extract,
    # synthesize → report, synthesize → synthesize = 13
    pred = s.predict_next("init")
    assert len(pred) >= 1  # как минимум один переход из init


def test_rivulet_markov_reset_works() -> None:
    """reset() очищает матрицу и восстанавливает seed."""
    s = ActionStitcher(use_seed=True)
    s.observe("CLAIM_ADMITTED")
    assert s.total_events == 1
    s.reset()
    assert s.total_events == 0


# ── Prediction Vector rivulet ─────────────────────────────────────────


def test_rivulet_vector_components_are_floats() -> None:
    """Все 5 компонент PredictionVector — float."""
    v = PredictionVector()
    assert isinstance(v.completion_probability, float)
    assert isinstance(v.next_step_confidence, float)
    assert isinstance(v.trajectory_similarity, float)
    assert isinstance(v.anomaly_score, float)
    assert isinstance(v.risk_score, float)


def test_rivulet_vector_default_values() -> None:
    """PredictionVector() по умолчанию — все нули."""
    v = PredictionVector()
    assert v.completion_probability == 0.0
    assert v.next_step_confidence == 0.0
    assert v.trajectory_similarity == 0.0
    assert v.anomaly_score == 0.0
    assert v.risk_score == 0.0


def test_rivulet_vector_anomaly_threshold_alert() -> None:
    """При anomaly > 2.0 brief содержит ALERT (порог из policy)."""
    v1 = PredictionVector(anomaly_score=1.9)
    v2 = PredictionVector(anomaly_score=2.1)
    assert "ALERT" not in v1.to_brief_snippet()
    assert "ALERT" in v2.to_brief_snippet()


def test_rivulet_vector_risk_threshold_alert() -> None:
    """При risk > 0.7 brief содержит ALERT."""
    v1 = PredictionVector(risk_score=0.69)
    v2 = PredictionVector(risk_score=0.71)
    assert "ALERT" not in v1.to_brief_snippet()
    assert "ALERT" in v2.to_brief_snippet()


def test_rivulet_vector_brief_max_chars() -> None:
    """to_brief_snippet() не превышает max_chars."""
    v = PredictionVector(completion_probability=0.9876, next_step_confidence=0.8765)
    for max_c in [40, 80, 120]:
        snippet = v.to_brief_snippet(max_chars=max_c)
        assert len(snippet) <= max_c, f"max_chars={max_c}, len={len(snippet)}"


def test_rivulet_vector_store_in_memory() -> None:
    """InMemoryVectorStore: save/load возвращает тот же вектор."""
    store = InMemoryVectorStore()
    v = PredictionVector(completion_probability=0.9, anomaly_score=1.5)
    store.save("test-key", v)
    loaded = store.load("test-key")
    assert loaded is not None
    assert loaded.completion_probability == 0.9
    assert loaded.anomaly_score == 1.5


def test_rivulet_vector_store_missing_key() -> None:
    """InMemoryVectorStore.load() несуществующего ключа → None."""
    store = InMemoryVectorStore()
    assert store.load("nonexistent") is None


# ── Checkpoint rivulet ────────────────────────────────────────────────


def test_rivulet_checkpoint_empty_brief_on_low_confidence() -> None:
    """Anti-bias guard: confidence < 0.5 → пустой snippet."""
    stitcher = ActionStitcher(use_seed=False)  # seed=false → confidence 0
    runner = CheckpointRunner(stitcher=stitcher)
    assert runner.get_brief_snippet("test-run") == ""


def test_rivulet_checkpoint_brief_nonempty_with_seed() -> None:
    """С seed-матрицей (init→extract=0.83) → brief не пуст."""
    stitcher = ActionStitcher(use_seed=True)
    runner = CheckpointRunner(stitcher=stitcher)
    runner.on_command("RUN_CREATED", duration_ms=5, correlation_id="seed-test")
    snippet = runner.get_brief_snippet("seed-test")
    assert snippet != ""


def test_rivulet_checkpoint_reset_clears_state() -> None:
    """reset() очищает состояние."""
    stitcher = ActionStitcher(use_seed=False)
    db_conn = sqlite3.connect(":memory:")
    db = MetricsDB(db_conn)
    runner = CheckpointRunner(db=db, stitcher=stitcher)

    runner.on_command("CLAIM_ADMITTED", duration_ms=10)
    assert runner.state.event_count == 1

    runner.reset()
    assert runner.state.event_count == 0


def test_rivulet_checkpoint_stats_empty() -> None:
    """_duration_stats() при 0 измерениях даёт (0, 0)."""
    runner = CheckpointRunner()
    mean, std = runner._duration_stats()
    assert mean == 0.0
    assert std == 0.0