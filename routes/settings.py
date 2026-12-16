from flask import Blueprint, current_app, jsonify, render_template, request

from database.db import DEFAULT_SETTINGS, get_settings, save_settings

settings = Blueprint("settings", __name__)

RANGES = {
    "refresh_interval": (2, 5),
    "latency_threshold": (10, 2000),
    "cpu_threshold": (1, 100),
    "ram_threshold": (1, 100),
    "history_duration": (1, 60),
}


@settings.get("/settings")
def settings_page():
    return render_template("settings.html")


@settings.get("/api/settings")
def api_get_settings():
    return jsonify(get_settings(current_app.config["DATABASE_PATH"]))


@settings.post("/api/settings")
def api_save_settings():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not payload:
        return jsonify({"error": "A JSON settings object is required"}), 400
    unknown = set(payload) - set(DEFAULT_SETTINGS)
    if unknown:
        return jsonify({"error": f"Unknown setting: {sorted(unknown)[0]}"}), 400
    validated = {}
    for key, value in payload.items():
        if key == "theme":
            if value not in ("dark", "light"):
                return jsonify({"error": "Theme must be dark or light"}), 400
            validated[key] = value
            continue
        if isinstance(value, bool) or not isinstance(value, int):
            return jsonify({"error": f"{key} must be an integer"}), 400
        minimum, maximum = RANGES[key]
        if not minimum <= value <= maximum:
            return jsonify(
                {"error": f"{key} must be between {minimum} and {maximum}"}
            ), 400
        validated[key] = value
    save_settings(current_app.config["DATABASE_PATH"], validated)
    return jsonify(get_settings(current_app.config["DATABASE_PATH"]))
