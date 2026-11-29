"""
prediction_vector.py — PredictionVector + VectorStore

5-мерный вектор состояния pipeline. 3 адаптера хранения.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Protocol, Sequence


# ── Vector ─────────────────────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class PredictionVector:
    """
    5-мерный вектор предсказания.

    - completion_probability [0..1]: вероятность успешного завершения
    - next_step_confidence  [0..1]: уверенность в следующем шаге
    - trajectory_similarity [0..1]: похожесть на эталонные траектории
    - anomaly_score         [0..∞]: z-score аномалии длительности
    - risk_score            [0..1]: комбинированный риск
    """

    completion_probability: float = 0.0
    next_step_confidence: float = 0.0
    trajectory_similarity: float = 0.0
    anomaly_score: float = 0.0
    risk_score: float = 0.0

    def to_brief_snippet(self, max_chars: int = 80) -> str:
        """Компактная строка для инжекции в brief."""
        if self.anomaly_score > 2.0 or self.risk_score > 0.7:
            return (
                f"[ALERT] anomaly={self.anomaly_score:.2f} "
                f"risk={self.risk_score:.2f}"
            )[:max_chars]
        return (
            f"[STATE] done={self.completion_probability:.2f} "
            f"next={self.next_step_confidence:.2f}"
        )[:max_chars]

    @classmethod
    def compute(
        cls,
        *,
        markov_predictions: dict[str, float],
        pipeline_duration_ms: float,
        duration_baseline: float,
        duration_std: float,
        reference_sequence: Sequence[str],
        current_sequence: Sequence[str],
        stale_count: int = 0,
    ) -> PredictionVector:
        """
        Вычислить вектор из сырых данных.

        Args:
            markov_predictions: результат ActionStitcher.predict_next()
            pipeline_duration_ms: длительность текущего шага
            duration_baseline: средняя длительность нормы
            duration_std: стандартное отклонение
            reference_sequence: эталонная последовательность состояний
            current_sequence: наблюдаемая последовательность
            stale_count: количество устаревших записей
        """
        # 1. completion_probability — сумма вероятностей terminal-состояний
        terminal_states = {"report", "synthesize"}
        comp = sum(
            p for s, p in markov_predictions.items() if s in terminal_states
        )

        # 2. next_step_confidence — максимальная вероятность
        conf = max(markov_predictions.values()) if markov_predictions else 0.0

        # 3. trajectory_similarity — LCS / longest reference
        sim = _lcs_ratio(reference_sequence, current_sequence)

        # 4. anomaly_score — z-score длительности
        anomaly = (
            abs(pipeline_duration_ms - duration_baseline) / max(duration_std, 0.001)
            if duration_std > 0
            else 0.0
        )

        # 5. risk_score — комбинация
        risk = anomaly * (1 - conf) + 0.1 * stale_count
        risk = min(risk, 1.0)  # клиппинг

        return cls(
            completion_probability=round(min(comp, 1.0), 4),
            next_step_confidence=round(min(conf, 1.0), 4),
            trajectory_similarity=round(min(sim, 1.0), 4),
            anomaly_score=round(anomaly, 4),
            risk_score=round(risk, 4),
        )


# ── LCS helper ─────────────────────────────────────────────────────────


def _lcs_ratio(ref: Sequence[str], obs: Sequence[str]) -> float:
    """Longest Common Subsequence ratio: len(lcs) / len(ref)."""
    if not ref:
        return 1.0
    n, m = len(ref), len(obs)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if ref[i - 1] == obs[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    return dp[n][m] / n


# ── Vector Store Protocol ──────────────────────────────────────────────


class VectorStore(Protocol):
    """Три уровня хранения: in-memory, SQLite, plan tree."""

    def save(self, key: str, vector: PredictionVector) -> None: ...
    def load(self, key: str) -> PredictionVector | None: ...


class InMemoryVectorStore:
    """Быстрое in-memory хранение (runtime.py)."""

    def __init__(self) -> None:
        self._store: dict[str, PredictionVector] = {}

    def save(self, key: str, vector: PredictionVector) -> None:
        self._store[key] = vector

    def load(self, key: str) -> PredictionVector | None:
        return self._store.get(key)


class SQLiteVectorStore:
    """Персистентное хранение (таблица prediction_cache в SQLite)."""

    _TABLE_DDL = """
        CREATE TABLE IF NOT EXISTS prediction_cache (
            key TEXT PRIMARY KEY,
            completion_probability REAL NOT NULL DEFAULT 0,
            next_step_confidence REAL NOT NULL DEFAULT 0,
            trajectory_similarity REAL NOT NULL DEFAULT 0,
            anomaly_score REAL NOT NULL DEFAULT 0,
            risk_score REAL NOT NULL DEFAULT 0,
            updated_at INTEGER NOT NULL
        )
    """

    def __init__(self, conn) -> None:
        import sqlite3
        self._conn: sqlite3.Connection = conn
        self._conn.executescript(self._TABLE_DDL)

    def save(self, key: str, vector: PredictionVector) -> None:
        import time
        import sqlite3
        try:
            self._conn.execute(
                """INSERT OR REPLACE INTO prediction_cache
                   (key, completion_probability, next_step_confidence,
                    trajectory_similarity, anomaly_score, risk_score, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    key,
                    vector.completion_probability,
                    vector.next_step_confidence,
                    vector.trajectory_similarity,
                    vector.anomaly_score,
                    vector.risk_score,
                    int(time.time()),
                ),
            )
            self._conn.commit()
        except sqlite3.Error:
            pass

    def load(self, key: str) -> PredictionVector | None:
        import sqlite3
        try:
            row = self._conn.execute(
                "SELECT completion_probability, next_step_confidence, "
                "trajectory_similarity, anomaly_score, risk_score "
                "FROM prediction_cache WHERE key = ?",
                (key,),
            ).fetchone()
            if row:
                return PredictionVector(
                    completion_probability=row[0],
                    next_step_confidence=row[1],
                    trajectory_similarity=row[2],
                    anomaly_score=row[3],
                    risk_score=row[4],
                )
        except sqlite3.Error:
            pass
        return None