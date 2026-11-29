"""
predictive_planner.py — ActionStitcher + Markov chain 1st order

Собирает последовательность событий pipeline и предсказывает следующий шаг.
6 состояний, 6×6 матрица переходов. Seed-матрица для холодного старта.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import FrozenSet

# ── Pipeline states ────────────────────────────────────────────────────

PIPELINE_STATES: FrozenSet[str] = frozenset({
    "init",       # RUN_CREATED
    "extract",    # PROPOSAL_RECEIVED, CLAIM_ADMITTED
    "validate",   # VALIDATION_RECORDED
    "verify",     # CLAIM_STATUS_CHANGED, EVIDENCE_ADMITTED
    "synthesize", # SNAPSHOT_CREATED
    "report",     # artifact_builder завершён
})

# Маппинг event_type (из r0/events.py) → состояние
EVENT_TO_STATE: dict[str, str] = {
    "RUN_CREATED": "init",
    "PROPOSAL_RECEIVED": "extract",
    "CLAIM_ADMITTED": "extract",
    "VALIDATION_RECORDED": "validate",
    "CLAIM_STATUS_CHANGED": "verify",
    "EVIDENCE_ADMITTED": "verify",
    "SNAPSHOT_CREATED": "synthesize",
}


# ── Seed-матрица для холодного старта ──────────────────────────────────

_SEED_TRANSITIONS: list[tuple[str, str, int]] = [
    ("init", "extract", 10),
    ("init", "init", 2),
    ("extract", "validate", 8),
    ("extract", "extract", 2),
    ("extract", "init", 1),
    ("validate", "verify", 7),
    ("validate", "validate", 1),
    ("validate", "extract", 2),
    ("verify", "synthesize", 6),
    ("verify", "verify", 2),
    ("verify", "extract", 1),
    ("synthesize", "report", 5),
    ("synthesize", "synthesize", 1),
]


# ── Markov chain ───────────────────────────────────────────────────────


@dataclass
class MarkovTransition:
    """Одна ячейка матрицы: from_state → to_state."""
    from_state: str
    to_state: str
    count: int = 0
    total: int = 0

    @property
    def probability(self) -> float:
        return self.count / self.total if self.total > 0 else 0.0


class ActionStitcher:
    """
    1st-order Markov chain для последовательности pipeline-событий.

    Использование:
        stitcher = ActionStitcher()
        stitcher.observe("CLAIM_ADMITTED")
        pred = stitcher.predict_next("extract")
        # → {"validate": 0.8, "extract": 0.2}
    """

    def __init__(self, use_seed: bool = True) -> None:
        # matrix[(from, to)] = MarkovTransition
        self._matrix: dict[tuple[str, str], MarkovTransition] = defaultdict(
            lambda: MarkovTransition(from_state="", to_state="")
        )
        self._total_events: int = 0
        self._last_state: str | None = None

        if use_seed:
            self._load_seed()

    def _load_seed(self) -> None:
        """Загружает seed-матрицу из _SEED_TRANSITIONS."""
        for from_s, to_s, count in _SEED_TRANSITIONS:
            key = (from_s, to_s)
            self._matrix[key] = MarkovTransition(
                from_state=from_s,
                to_state=to_s,
                count=count,
                total=self._total_for(from_s) + count,
            )

    def _total_for(self, state: str) -> int:
        """Сумма count для всех to из данного state."""
        return sum(
            t.count for k, t in self._matrix.items() if k[0] == state
        )

    def observe(self, event_type: str) -> str | None:
        """
        Записать событие в цепь. Возвращает название состояния или None,
        если event_type не маппится.
        """
        state = EVENT_TO_STATE.get(event_type)
        if state is None:
            return None

        if self._last_state is not None and self._last_state != state:
            key = (self._last_state, state)
            trans = self._matrix[key]
            total = self._total_for(self._last_state)
            self._matrix[key] = MarkovTransition(
                from_state=self._last_state,
                to_state=state,
                count=trans.count + 1,
                total=total + 1,
            )

            # Обновляем total для всех переходов из того же from_state
            for k in list(self._matrix.keys()):
                if k[0] == self._last_state:
                    old = self._matrix[k]
                    self._matrix[k] = MarkovTransition(
                        from_state=old.from_state,
                        to_state=old.to_state,
                        count=old.count,
                        total=total + 1,
                    )

        self._last_state = state
        self._total_events += 1
        return state

    def predict_next(self, current_state: str) -> dict[str, float]:
        """
        Возвращает {state: probability} для следующего шага.
        Если состояния нет в матрице — пустой словарь.
        """
        result: dict[str, float] = {}
        for (from_s, to_s), trans in self._matrix.items():
            if from_s == current_state:
                result[to_s] = round(trans.probability, 4)
        return dict(sorted(result.items(), key=lambda x: -x[1]))

    @property
    def total_events(self) -> int:
        return self._total_events

    def reset(self) -> None:
        """Сброс (для тестов)."""
        self._matrix.clear()
        self._total_events = 0
        self._last_state = None
        self._load_seed()