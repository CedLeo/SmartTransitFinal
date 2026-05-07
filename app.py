from __future__ import annotations

from datetime import datetime
from pathlib import Path

from flask import Flask, Response, jsonify, render_template

from config.terminals import TERMINALS, get_terminal, public_terminal_list
from forecasting_ai import forecaster
from people_counter import processors
from route_ai import build_route_suggestion

BASE_DIR = Path(__file__).resolve().parent

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static"),
)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/commuter")
def commuter():
    return render_template("commuter.html")


@app.route("/dashboard")
def dashboard():
    return render_template("lgu_dashboard.html")


@app.route("/api/terminals")
def api_terminals():
    return jsonify({"terminals": public_terminal_list()})


@app.route("/api/terminal/<terminal_id>")
def api_terminal_status(terminal_id: str):
    terminal = get_terminal(terminal_id)

    if terminal is None or terminal_id not in processors:
        return jsonify({"error": "Terminal not found"}), 404

    processor = processors[terminal_id]
    status = processor.last_status

    prediction = forecaster.predict(
        terminal_id,
        status.people_count,
        terminal,
    )

    suggestion = build_route_suggestion(
        prediction,
        status.people_count,
        terminal,
    )

    return jsonify(
        {
            "terminal": {
                "id": terminal["id"],
                "name": terminal["name"],
                "short_name": terminal["short_name"],
                "area": terminal["area"],
                "gate": terminal["gate"],
                "mode": terminal["mode"],
                "conf": terminal["conf"],
            },
            "live": {
                "timestamp_iso": status.timestamp_iso,
                "timestamp_label": datetime.fromisoformat(
                    status.timestamp_iso
                ).strftime("%b %d, %I:%M:%S %p"),
                "people_count": status.people_count,
                "inference_ms": status.inference_ms,
                "source": status.source,
                "video_available": status.video_available,
                "model_available": status.model_available,
            },
            "prediction": {
                "people_count": prediction.people_count,
                "people_smoothed": prediction.people_smoothed,
                "estimated_wait_minutes": prediction.estimated_wait_minutes,
                "service_level": prediction.service_level,
                "queue_note": prediction.queue_note,
                "confidence": prediction.confidence,
                "trend": prediction.trend,
                "trend_score": prediction.trend_score,
                "forecast": [
                    {
                        "label": point.label,
                        "minutes_from_now": point.minutes_from_now,
                        "estimated_wait_minutes": point.estimated_wait_minutes,
                        "expected_people": point.expected_people,
                    }
                    for point in prediction.forecast
                ],
            },
            "route_suggestion": suggestion,
        }
    )


@app.route("/video_feed/<terminal_id>")
def video_feed(terminal_id: str):
    terminal = get_terminal(terminal_id)

    if terminal is None or terminal_id not in processors:
        return "Terminal not found", 404

    return Response(
        processors[terminal_id].mjpeg_stream(fps_cap=5.0),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@app.route("/api/dashboard/prototype")
def api_dashboard_prototype():
    dashboard_cards = []

    for terminal_id, terminal in TERMINALS.items():
        processor = processors[terminal_id]
        status = processor.last_status

        prediction = forecaster.predict(
            terminal_id,
            status.people_count,
            terminal,
        )

        suggestion = build_route_suggestion(
            prediction,
            status.people_count,
            terminal,
        )

        urgency_score = (
            prediction.estimated_wait_minutes
            + max(0, prediction.trend_score * 2)
            + (15 if prediction.service_level == "Heavy" else 0)
            + (7 if prediction.service_level == "Moderate" else 0)
        )

        dashboard_cards.append(
            {
                "terminal": {
                    "id": terminal_id,
                    "name": terminal["name"],
                    "area": terminal["area"],
                    "mode": terminal["mode"],
                },
                "queue_length": prediction.people_smoothed,
                "estimated_wait_minutes": prediction.estimated_wait_minutes,
                "service_level": prediction.service_level,
                "confidence": prediction.confidence,
                "trend": prediction.trend,
                "trend_score": prediction.trend_score,
                "urgency_score": urgency_score,
                "forecast": [
                    {
                        "label": point.label,
                        "wait": point.estimated_wait_minutes,
                        "people": point.expected_people,
                    }
                    for point in prediction.forecast
                ],
                "source": status.source,
                "recommendation": suggestion,
            }
        )

    dashboard_cards.sort(
        key=lambda item: item["urgency_score"],
        reverse=True,
    )

    return jsonify(
        {
            "meta": {
                "last_updated": datetime.now().strftime("%b %d, %I:%M %p"),
                "coverage": "PITX Gate 3 and España Jeepney Terminal demo feeds",
                "privacy": "Only anonymous counts are used. No faces or names are saved.",
                "main_sdg": "SDG 11: Sustainable Cities and Communities",
            },
            "terminals": dashboard_cards,
        }
    )


if __name__ == "__main__":
    app.run(
        debug=True,
        host="0.0.0.0",
        port=5001,
    )