"""
checkpoint_hook.py — Интеграционная обвязка harness + observer + stitcher.

Формализованный checkpoint-механизм: после каждого ключевого события в pipeline
вызываются зарегистрированные функции-наблюдатели (hooks).
Каждый hook детерминирован, fail-open, пишет в SQLite.

Использование в runtime.py:
    from researcher_core.checkpoint_hook import CheckpointRunner
    runner = CheckpointRunner(db=metrics_db, stitcher=stitcher)
    # после execute:
    runner.on_command(duration_ms=12.3, command_type="ADMIT_PROPOSAL_BATCH",
                      entity_count=5, correlation_id="...")

Использование в harness.py:
    auditor = auditor.record("CLAIM_ADMITTED", cid, {})
    checkpoint.on_event("CLAIM_ADMITTED", cid, duration_ms=0)
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

from researcher_core.observability import MetricsDB, MetricSample
from researcher_core.predictive_planner import ActionStitcher
from researcher_core.prediction_vector import (
    PredictionVector,
    InMemoryVectorStore,
)


@dataclass
class CheckpointState:
    """Текущее состояние checkpoint: последнее событие, вектор, статистика."""

    last_event_type: str = ""
    last_correlation_id: str = ""
    last_duration_ms: float = 0.0
    event_count: int = 0
    pipeline_state: str = "init"
    prediction_vector: PredictionVector = field(
        default_factory=PredictionVector
    )


# Типы hook-функций
OnCommandHook = Callable[
    [str, float, int, str], None
]  # (event_type, duration_ms, entity_count, correlation_id)
OnEventHook = Callable[[str, str, float], None]  # (event_type, correlation_id, duration_ms)


class CheckpointRunner:
    """
    Центральный координатор наблюдателей.

    Собирает:
    - MetricsObserver данные (duration_ms, entity_count)
    - ActionStitcher последовательности событий
    - PredictionVector (5-dim вектор)

    Каждый метод fail-open: ошибка в одном hook не ломает pipeline.
    """

    def __init__(
        self,
        db: MetricsDB | None = None,
        stitcher: ActionStitcher | None = None,
        vector_store: InMemoryVectorStore | None = None,
    ) -> None:
        self._db = db
        self._stitcher = stitcher
        self._vector_store = vector_store or InMemoryVectorStore()
        self._state = CheckpointState()
        self._command_hooks: list[OnCommandHook] = []
        self._event_hooks: list[OnEventHook] = []

        # Базовая статистика для z-score
        self._duration_sum: float = 0.0
        self._duration_sq_sum: float = 0.0
        self._duration_count: int = 0

    # ── Регистрация кастомных hook-ов ──────────────────────────────

    def add_command_hook(self, hook: OnCommandHook) -> None:
        """Добавить hook, вызываемый после execute()."""
        self._command_hooks.append(hook)

    def add_event_hook(self, hook: OnEventHook) -> None:
        """Добавить hook, вызываемый после record()."""
        self._event_hooks.append(hook)

    # ── Основные точки входа ────────────────────────────────────────

    def on_command(
        self,
        event_type: str,
        duration_ms: float,
        entity_count: int = 0,
        correlation_id: str = "",
    ) -> None:
        """
        Вызывается после CommandHandlerPort.execute().

        Args:
            event_type: тип события (CLAIM_ADMITTED, VALIDATION_RECORDED...)
            duration_ms: длительность выполнения
            entity_count: количество сущностей (claims, sources...)
            correlation_id: идентификатор корреляции
        """
        self._state.last_event_type = event_type
        self._state.last_correlation_id = correlation_id
        self._state.last_duration_ms = duration_ms
        self._state.event_count += 1

        # 1. Metrics → SQLite (fail-open)
        if self._db is not None:
            self._db.record(
                MetricSample(
                    operation="checkpoint_hook",
                    event_type=event_type,
                    duration_ms=round(duration_ms, 2),
                    entity_count=entity_count,
                    timestamp_ms=int(time.time() * 1000),
                    correlation_id=correlation_id,
                )
            )

        # 2. ActionStitcher → Markov chain (fail-open)
        if self._stitcher is not None:
            state = self._stitcher.observe(event_type)
            if state:
                self._state.pipeline_state = state

        # 3. PredictionVector → обновление (fail-open)
        if self._stitcher is not None:
            predictions = self._stitcher.predict_next(self._state.pipeline_state)
            mean_dur, std_dur = self._duration_stats()
            self._state.prediction_vector = PredictionVector.compute(
                markov_predictions=predictions,
                pipeline_duration_ms=duration_ms,
                duration_baseline=mean_dur,
                duration_std=std_dur,
                reference_sequence=[
                    "init", "extract", "validate", "verify", "synthesize", "report"
                ],
                current_sequence=list(self._stitcher._matrix.keys())
                if hasattr(self._stitcher, "_matrix")
                else [],
            )
            self._vector_store.save(
                f"run:{correlation_id}" if correlation_id else "run:last",
                self._state.prediction_vector,
            )

        # 4. Кастомные hook-и (fail-open)
        for hook in self._command_hooks:
            try:
                hook(event_type, duration_ms, entity_count, correlation_id)
            except Exception:
                pass

        # 5. Обновление статистики для z-score
        self._duration_sum += duration_ms
        self._duration_sq_sum += duration_ms * duration_ms
        self._duration_count += 1

    def on_event(
        self,
        event_type: str,
        correlation_id: str = "",
        duration_ms: float = 0.0,
    ) -> None:
        """
        Вызывается после TraceAuditor.record().

        Более лёгкая версия on_command — без entity_count,
        только Markov + кастомные hook-и.
        """
        self._state.last_event_type = event_type
        self._state.last_correlation_id = correlation_id
        self._state.event_count += 1

        if self._stitcher is not None:
            self._stitcher.observe(event_type)

        for hook in self._event_hooks:
            try:
                hook(event_type, correlation_id, duration_ms)
            except Exception:
                pass

    # ── Состояние ───────────────────────────────────────────────────

    @property
    def state(self) -> CheckpointState:
        return self._state

    def get_current_vector(self, correlation_id: str = "") -> PredictionVector:
        """Текущий prediction vector из in-memory store."""
        key = f"run:{correlation_id}" if correlation_id else "run:last"
        vec = self._vector_store.load(key)
        return vec or PredictionVector()

    def _duration_stats(self) -> tuple[float, float]:
        """(mean, std) длительности для z-score."""
        if self._duration_count < 2:
            return (self._duration_sum / max(self._duration_count, 1), 0.0)
        mean = self._duration_sum / self._duration_count
        variance = (
            self._duration_sq_sum / self._duration_count - mean * mean
        )
        return (mean, max(variance ** 0.5, 0.001))

    def get_brief_snippet(self, correlation_id: str = "") -> str:
        """Компактная строка для инжекции в brief агента."""
        vec = self.get_current_vector(correlation_id)
        snippet = vec.to_brief_snippet()

        # Скрываем, если confidence < 0.5 (anti-bias guard)
        if vec.next_step_confidence < 0.5 and "ALERT" not in snippet:
            return ""

        return snippet

    def reset(self) -> None:
        """Сброс состояния (для тестов)."""
        self._state = CheckpointState()
        self._duration_sum = 0.0
        self._duration_sq_sum = 0.0
        self._duration_count = 0