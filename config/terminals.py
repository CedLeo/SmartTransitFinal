from __future__ import annotations

from pathlib import Path
from typing import Dict, TypedDict

BASE_DIR = Path(__file__).resolve().parent.parent


class TerminalConfig(TypedDict):
    id: str
    name: str
    short_name: str
    area: str
    gate: str
    mode: str
    video: Path
    model: Path
    conf: float
    capacity: int
    headway_min: int
    boarding_rate_per_min: int
    base_delay_min: int
    recommended_action_light: str
    recommended_action_moderate: str
    recommended_action_heavy: str


DEFAULT_MODEL = BASE_DIR / "yolo11s.pt"

TERMINALS: Dict[str, TerminalConfig] = {
    "pitx": {
        "id": "pitx",
        "name": "PITX Gate 3",
        "short_name": "PITX",
        "area": "Parañaque Integrated Terminal Exchange",
        "gate": "Gate 3 - EDSA Carousel Bay",
        "mode": "Bus terminal",
        "video": BASE_DIR / "data" / "pitx_rush_hour.mp4",
        "model": DEFAULT_MODEL,
        "conf": 0.10,
        "capacity": 45,
        "headway_min": 6,
        "boarding_rate_per_min": 9,
        "base_delay_min": 3,
        "recommended_action_light": "Stay with PITX for now. The current queue is manageable.",
        "recommended_action_moderate": "Queue is building. Show the wait time before commuters join the line and prepare another boarding lane.",
        "recommended_action_heavy": "Warn commuters before entry, add staff near the gate, and suggest nearby transfer options.",
    },

    "espana": {
        "id": "espana",
        "name": "España Jeepney Terminal",
        "short_name": "España",
        "area": "España Boulevard",
        "gate": "Jeepney loading queue",
        "mode": "Jeepney terminal",
        "video": BASE_DIR / "data" / "espana_rush_hour.mp4",
        "model": DEFAULT_MODEL,
        "conf": 0.25,
        "capacity": 13,
        "headway_min": 4,
        "boarding_rate_per_min": 7,
        "base_delay_min": 2,
        "recommended_action_light": "Stay with the España jeepney queue. The line is still moving normally.",
        "recommended_action_moderate": "Queue is building. Commuters should check if nearby parallel routes are faster before joining.",
        "recommended_action_heavy": "Heavy crowding is visible. Recommend alternate loading points and add queue marshals.",
    },
        "espana 2": {
        "id": "espana2",
        "name": "España Jeepney Terminal 2",
        "short_name": "España",
        "area": "España Boulevard",
        "gate": "Jeepney loading queue",
        "mode": "Jeepney terminal",
        "video": BASE_DIR / "data" / "espana_rush_hour_2.mp4",
        "model": DEFAULT_MODEL,
        "conf": 0.25,
        "capacity": 20,
        "headway_min": 4,
        "boarding_rate_per_min": 7,
        "base_delay_min": 2,
        "recommended_action_light": "Stay with the España jeepney queue. The line is still moving normally.",
        "recommended_action_moderate": "Queue is building. Commuters should check if nearby parallel routes are faster before joining.",
        "recommended_action_heavy": "Heavy crowding is visible. Recommend alternate loading points and add queue marshals.",
    },
}


def get_terminal(terminal_id: str) -> TerminalConfig | None:
    return TERMINALS.get(terminal_id.lower().strip())


def public_terminal_list() -> list[dict[str, str]]:
    return [
        {
            "id": terminal_id,
            "name": config["name"],
            "short_name": config["short_name"],
            "area": config["area"],
            "gate": config["gate"],
            "mode": config["mode"],
        }
        for terminal_id, config in TERMINALS.items()
    ]