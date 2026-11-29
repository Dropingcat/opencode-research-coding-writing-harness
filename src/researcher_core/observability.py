"""
observability.py — MetricsObserver + MetricsDB

Port-wrapper декоратор для сбора runtime-метрик с 9 портов researcher-core.
Пишет напрямую в SQLite (таблица metrics) — без OTel, без async exporters.
"""

from __future__ import annotations

import time
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

# ── Types ──────────────────────────────────────────────────────────────

MetricKey = tuple[str, str]  # (operation, event_type)


@dataclass(frozen=True, slots=True)
class MetricSample:
    """Одна запись метрики — строка в SQLite."""

    operation: str
    event_type: str
    duration_ms: float
    entity_count: int
    timestamp_ms: int
    correlation_id: str = ""


# ── Storage ────────────────────────────────────────────────────────────


class MetricsDB:
    """SQLite-адаптер для метрик. Пишет в тот же файл, что и state/events."""

    _TABLE_DDL = """
        CREATE TABLE IF NOT EXISTS metrics (
            seq         INTEGER PRIMARY KEY AUTOINCREMENT,
            operation   TEXT NOT NULL,
            event_type  TEXT NOT NULL DEFAULT '',
            duration_ms REAL NOT NULL,
            entity_count INTEGER NOT NULL DEFAULT 0,
            timestamp_ms INTEGER NOT NULL,
            correlation_id TEXT
        );
    """

    _INSERT_SQL = """
        INSERT INTO metrics (operation, event_type, duration_ms, entity_count, timestamp_ms, correlation_id)
        VALUES (?, ?, ?, ?, ?, ?)
    """

    _RETENTION_SQL = """
        DELETE FROM metrics WHERE seq <= (
            SELECT COALESCE(MAX(seq) - ?, 0)
            FROM metrics
        )
    """

    def __init__(self, conn: sqlite3.Connection, keep_samples: int = 100_000) -> None:
        self._conn = conn
        self._keep = keep_samples
        self._conn.executescript(self._TABLE_DDL)

    def record(self, sample: MetricSample) -> None:
        """Одна запись метрики. Никогда не падает — изолированный try."""
        try:
            self._conn.execute(
                self._INSERT_SQL,
                (
                    sample.operation,
                    sample.event_type,
                    sample.duration_ms,
                    sample.entity_count,
                    sample.timestamp_ms,
                    sample.correlation_id,
                ),
            )
            self._conn.commit()
        except sqlite3.Error:
            pass  # fail-open: метрики не должны ломать pipeline

    def enforce_retention(self) -> None:
        """Удаляет самые старые записи, оставляя keep_samples последних."""
        try:
            self._conn.execute(self._RETENTION_SQL, (self._keep,))
            self._conn.commit()
        except sqlite3.Error:
            pass

    def query(
        self,
        operation: str | None = None,
        event_type: str | None = None,
        limit: int = 100,
    ) -> list[MetricSample]:
        """Read-only запрос для аналитики и тестов."""
        parts: list[str] = ["SELECT operation, event_type, duration_ms, entity_count, timestamp_ms, correlation_id FROM metrics WHERE 1=1"]
        params: list[Any] = []
        if operation:
            parts.append("AND operation = ?")
            params.append(operation)
        if event_type:
            parts.append("AND event_type = ?")
            params.append(event_type)
        parts.append("ORDER BY seq DESC LIMIT ?")
        params.append(limit)

        rows = self._conn.execute(" ".join(parts), params).fetchall()
        return [
            MetricSample(
                operation=r[0],
                event_type=r[1],
                duration_ms=r[2],
                entity_count=r[3],
                timestamp_ms=r[4],
                correlation_id=r[5] or "",
            )
            for r in rows
        ]


# ── Observer ───────────────────────────────────────────────────────────


class MetricsObserver:
    """
    Port-wrapper: оборачивает адаптер порта и записывает метрики вызовов.

    Использование в runtime.py:
        port = MetricsObserver(wrapped=real_adapter, metrics_db=db, operation="execute")
        # port можно использовать как real_adapter — он реализует тот же протокол
    """

    def __init__(
        self,
        wrapped: object,
        metrics_db: MetricsDB,
        operation: str,
        get_event_type: Callable[[tuple[Any, ...], dict[str, Any]], str] | None = None,
    ) -> None:
        self._wrapped = wrapped
        self._db = metrics_db
        self._operation = operation
        self._get_event_type = get_event_type or (lambda args, kwargs: "")

    @property
    def wrapped(self) -> object:
        """Доступ к оригинальному адаптеру для прямых вызовов (например в тестах)."""
        return self._wrapped

    def observe(self, *args: Any, **kwargs: Any) -> Any:
        """
        Замерить и выполнить.
        Вызывается из декоратора порта.
        """
        t0 = time.monotonic()
        event_type = self._get_event_type(args, kwargs)
        try:
            result = self._wrapped(*args, **kwargs)  # type: ignore[call-arg]
            duration = (time.monotonic() - t0) * 1000
            entity_count: int = 0
            if hasattr(result, "accepted_ids") and result.accepted_ids:
                entity_count = len(result.accepted_ids)
            elif isinstance(result, list):
                entity_count = len(result)
            self._db.record(
                MetricSample(
                    operation=self._operation,
                    event_type=event_type,
                    duration_ms=round(duration, 2),
                    entity_count=entity_count,
                    timestamp_ms=int(t0 * 1000),
                    correlation_id=kwargs.get("correlation_id", ""),
                )
            )
            return result
        except BaseException:
            duration = (time.monotonic() - t0) * 1000
            self._db.record(
                MetricSample(
                    operation=self._operation + ".error",
                    event_type=event_type,
                    duration_ms=round(duration, 2),
                    entity_count=0,
                    timestamp_ms=int(t0 * 1000),
                    correlation_id=kwargs.get("correlation_id", ""),
                )
            )
            raise

    @classmethod
    def wrap_port(
        cls,
        adapter: object,
        metrics_db: MetricsDB,
        operation: str,
        get_event_type: Callable[[tuple[Any, ...], dict[str, Any]], str] | None = None,
    ) -> MetricsObserver:
        """Factory-метод: создать обёртку для адаптера."""
        return cls(wrapped=adapter, metrics_db=metrics_db, operation=operation, get_event_type=get_event_type)