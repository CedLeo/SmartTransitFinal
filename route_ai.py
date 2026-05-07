from __future__ import annotations

from typing import Dict

from config.terminals import TERMINALS, TerminalConfig
from forecasting_ai import WaitPrediction


def _best_available_alternative(current_terminal_id: str) -> dict[str, str] | None:
    for terminal_id, terminal in TERMINALS.items():
        if terminal_id != current_terminal_id:
            return {
                "id": terminal_id,
                "name": terminal["name"],
                "area": terminal["area"],
                "mode": terminal["mode"],
            }

    return None


def build_route_suggestion(
    prediction: WaitPrediction,
    people_count: int,
    config: TerminalConfig,
) -> Dict[str, object]:
    wait = prediction.estimated_wait_minutes
    level = prediction.service_level
    trend = prediction.trend

    alternative = _best_available_alternative(config["id"])

    forecast_peak = max(point.estimated_wait_minutes for point in prediction.forecast)
    worsening = forecast_peak > wait + 4 or "Rising" in trend

    if level == "Light" and not worsening:
        return {
            "is_optimal": True,
            "title": f"Stay with {config['short_name']} for now",
            "message": config["recommended_action_light"],
            "time_saved_minutes": 0,
            "impact": "Commuter guidance",
            "severity": "low",
            "alternative": None,
        }

    if level == "Moderate" or worsening:
        saved = max(5, wait - 12)

        return {
            "is_optimal": False,
            "title": "Check alternatives before joining the line",
            "message": config["recommended_action_moderate"],
            "time_saved_minutes": saved,
            "impact": "Early warning",
            "severity": "medium",
            "alternative": alternative,
            "context": {
                "terminal_wait_minutes": wait,
                "forecast_peak_wait_minutes": forecast_peak,
                "visible_people": people_count,
                "trend": trend,
                "assumed_alternative_wait_minutes": max(4, wait - saved),
            },
        }

    saved = max(10, wait - 14)

    return {
        "is_optimal": False,
        "title": "Crowding alert: guide commuters now",
        "message": config["recommended_action_heavy"],
        "time_saved_minutes": saved,
        "impact": "Crowd response",
        "severity": "high",
        "alternative": alternative,
        "context": {
            "terminal_wait_minutes": wait,
            "forecast_peak_wait_minutes": forecast_peak,
            "visible_people": people_count,
            "trend": trend,
            "assumed_alternative_wait_minutes": max(4, wait - saved),
        },
    }