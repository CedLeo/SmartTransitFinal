from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from math import ceil
from typing import Deque, Dict, List

from config.terminals import TerminalConfig


@dataclass
class ForecastPoint:
    label: str
    minutes_from_now: int
    estimated_wait_minutes: int
    expected_people: int


@dataclass
class WaitPrediction:
    people_count: int
    people_smoothed: int
    estimated_wait_minutes: int
    service_level: str
    queue_note: str
    confidence: int
    trend: str
    trend_score: int
    forecast: List[ForecastPoint]


class TerminalWaitForecaster:
    def __init__(self) -> None:
        self._recent_counts: Dict[str, Deque[int]] = defaultdict(lambda: deque(maxlen=18))

    def _smoothed_count(self, terminal_id: str, current: int) -> int:
        history = self._recent_counts[terminal_id]
        history.append(max(0, int(current)))

        values = sorted(history)

        if len(values) >= 6:
            values = values[1:-1]

        return int(round(sum(values) / max(len(values), 1)))

    def _trend_score(self, terminal_id: str) -> int:
        history = list(self._recent_counts[terminal_id])

        if len(history) < 6:
            return 0

        first_half = history[: len(history) // 2]
        second_half = history[len(history) // 2 :]

        first_avg = sum(first_half) / max(len(first_half), 1)
        second_avg = sum(second_half) / max(len(second_half), 1)

        return int(round(second_avg - first_avg))

    @staticmethod
    def _trend_label(score: int) -> str:
        if score >= 8:
            return "Rising fast"

        if score >= 3:
            return "Rising"

        if score <= -8:
            return "Dropping fast"

        if score <= -3:
            return "Dropping"

        return "Stable"

    @staticmethod
    def _level(wait: int) -> str:
        if wait >= 25:
            return "Heavy"

        if wait >= 16:
            return "Moderate"

        return "Light"

    @staticmethod
    def _note(level: str, trend: str) -> str:
        if level == "Heavy" and "Rising" in trend:
            return "Heavy crowding is getting worse. Warn commuters before they join the queue."

        if level == "Heavy":
            return "Heavy crowding is visible. Terminal staff should respond now."

        if level == "Moderate" and "Rising" in trend:
            return "Queue is building. Prepare an early response before it becomes heavy."

        if level == "Moderate":
            return "Queue is manageable but should be monitored closely."

        return "Queue is light. The current terminal choice is still practical."

    def _estimate_wait_from_people(self, people: int, config: TerminalConfig) -> int:
        capacity = max(1, int(config["capacity"]))
        headway = max(1, int(config["headway_min"]))
        boarding_rate = max(1, int(config["boarding_rate_per_min"]))
        base_delay = max(0, int(config["base_delay_min"]))

        cycles_needed = max(1, ceil(people / capacity))
        dispatch_delay = (cycles_needed - 1) * headway
        boarding_time = min(headway, int(round(people / boarding_rate)))

        return max(4, min(60, int(base_delay + dispatch_delay + boarding_time)))

    def _build_forecast(
        self,
        terminal_id: str,
        current_people: int,
        trend_score: int,
        config: TerminalConfig,
    ) -> List[ForecastPoint]:
        forecast_points: List[ForecastPoint] = []

        time_steps = [
            ("Now", 0),
            ("+15m", 15),
            ("+30m", 30),
            ("+45m", 45),
        ]

        for label, minutes in time_steps:
            trend_multiplier = minutes / 15
            projected_people = int(round(current_people + (trend_score * trend_multiplier)))

            projected_people = max(0, min(160, projected_people))
            projected_wait = self._estimate_wait_from_people(projected_people, config)

            forecast_points.append(
                ForecastPoint(
                    label=label,
                    minutes_from_now=minutes,
                    estimated_wait_minutes=projected_wait,
                    expected_people=projected_people,
                )
            )

        return forecast_points

    def predict(
        self,
        terminal_id: str,
        current_people_count: int,
        config: TerminalConfig,
    ) -> WaitPrediction:
        raw_count = max(0, int(current_people_count))
        people = self._smoothed_count(terminal_id, raw_count)

        trend_score = self._trend_score(terminal_id)
        trend = self._trend_label(trend_score)

        wait = self._estimate_wait_from_people(people, config)
        level = self._level(wait)
        forecast = self._build_forecast(terminal_id, people, trend_score, config)

        confidence = 91

        if raw_count == 0:
            confidence = 72
        elif abs(raw_count - people) > 12:
            confidence = 84

        return WaitPrediction(
            people_count=raw_count,
            people_smoothed=people,
            estimated_wait_minutes=wait,
            service_level=level,
            queue_note=self._note(level, trend),
            confidence=confidence,
            trend=trend,
            trend_score=trend_score,
            forecast=forecast,
        )


forecaster = TerminalWaitForecaster()