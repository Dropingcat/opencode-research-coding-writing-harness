"""
Tests for predictive_planner.py and prediction_vector.py — Wave 1 base.
"""

from researcher_core.predictive_planner import ActionStitcher, EVENT_TO_STATE
from researcher_core.prediction_vector import PredictionVector, _lcs_ratio


# ── ActionStitcher tests ──────────────────────────────────────────────


def test_markov_observes_event() -> None:
    """После observe() обновляется матрица."""
    s = ActionStitcher(use_seed=False)
    s.observe("CLAIM_ADMITTED")  # → extract
    s.observe("VALIDATION_RECORDED")  # → validate
    s.observe("EVIDENCE_ADMITTED")  # → verify

    assert s.total_events == 3
    pred = s.predict_next("validate")
    assert "verify" in pred  # validate→verify — ожидаемый переход


def test_markov_predict_next() -> None:
    """predict_next() возвращает вероятности."""
    s = ActionStitcher(use_seed=True)
    # init → extract (10 раз), init → init (2 раза) в seed
    pred = s.predict_next("init")
    assert "extract" in pred
    assert pred["extract"] > pred.get("init", 0)


def test_seed_matrix_loaded() -> None:
    """Seed-матрица загружается при use_seed=True."""
    s = ActionStitcher(use_seed=True)
    assert s.total_events == 0  # seed не увеличивает счётчик
    # Но predict должен что-то вернуть
    for state in ["init", "extract", "validate", "verify", "synthesize"]:
        pred = s.predict_next(state)
        assert len(pred) > 0, f"Empty prediction for state={state}"


def test_empty_matrix_returns_empty() -> None:
    """Без seed и без событий predict возвращает пустой словарь."""
    s = ActionStitcher(use_seed=False)
    assert s.predict_next("init") == {}


def test_event_to_state_mapping_coverage() -> None:
    """Все ключевые event_type маппятся в состояния."""
    for event_type in [
        "RUN_CREATED",
        "PROPOSAL_RECEIVED",
        "CLAIM_ADMITTED",
        "VALIDATION_RECORDED",
        "CLAIM_STATUS_CHANGED",
        "EVIDENCE_ADMITTED",
        "SNAPSHOT_CREATED",
    ]:
        assert event_type in EVENT_TO_STATE, f"{event_type} not mapped"


# ── PredictionVector tests ────────────────────────────────────────────


def test_vector_anomaly_alert() -> None:
    """При anomaly > 2.0 brief содержит ALERT."""
    v = PredictionVector(anomaly_score=2.5)
    assert "ALERT" in v.to_brief_snippet()


def test_vector_no_alert_normal() -> None:
    """При нормальных значениях brief содержит STATE."""
    v = PredictionVector(
        completion_probability=0.85,
        next_step_confidence=0.72,
    )
    snippet = v.to_brief_snippet()
    assert "ALERT" not in snippet
    assert "STATE" in snippet


def test_vector_compute_known_values() -> None:
    """compute() даёт предсказуемый результат."""
    v = PredictionVector.compute(
        markov_predictions={"report": 0.8, "synthesize": 0.2},
        pipeline_duration_ms=100.0,
        duration_baseline=80.0,
        duration_std=10.0,
        reference_sequence=["init", "extract", "validate"],
        current_sequence=["init", "extract", "validate"],
        stale_count=0,
    )
    assert v.completion_probability > 0.9  # 0.8 + 0.2
    assert v.trajectory_similarity == 1.0  # полное совпадение
    assert v.anomaly_score == 2.0  # |100-80|/10


def test_vector_lcs_ratio() -> None:
    """LCS ratio считается корректно."""
    assert _lcs_ratio(["a", "b", "c"], ["a", "b", "c"]) == 1.0
    assert _lcs_ratio(["a", "b", "c"], ["a", "c"]) == 2 / 3
    assert _lcs_ratio(["a", "b", "c"], []) == 0.0
    assert _lcs_ratio([], ["a", "b"]) == 1.0


# ── guard PII tests ────────────────────────────────────────────────────


def test_guard_pii_email() -> None:
    """PII-email должен блокироваться scan_text()."""
    from researcher_core.guard import scan_text
    report = scan_text("my email is test@example.com", provenance="untrusted")
    assert report.verdict == "FAIL" or report.high_count > 0, "email not blocked by guard"


def test_guard_pii_ssn() -> None:
    """PII-SSN должен блокироваться scan_text()."""
    from researcher_core.guard import scan_text
    report = scan_text("my ssn is 123-45-6789", provenance="untrusted")
    assert report.verdict == "FAIL" or report.high_count > 0, "SSN not blocked by guard"


def test_guard_pii_phone() -> None:
    """PII-phone должен блокироваться scan_text()."""
    from researcher_core.guard import scan_text
    report = scan_text("call me at +1-555-123-4567", provenance="untrusted")
    assert report.verdict == "FAIL" or report.high_count > 0, "phone not blocked by guard"