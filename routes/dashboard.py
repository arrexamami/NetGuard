from datetime import datetime, timezone

from flask import Blueprint, current_app, jsonify, render_template, request

from database.db import clear_history, query_history, query_logs
from modules.connectivity import check_connectivity
from modules.logger import log_event

dashboard = Blueprint("dashboard", __name__)


@dashboard.get("/")
def index():
    return render_template("index.html")


@dashboard.get("/logs")
def logs_page():
    return render_template("logs.html")


@dashboard.get("/api/status")
def api_status():
    try:
        return jsonify(current_app.extensions["netguard"].sample())
    except Exception:
        current_app.logger.exception("Unable to collect monitoring sample")
        log_event(
            current_app.config["DATABASE_PATH"],
            "error",
            "monitoring",
            "A monitoring sample could not be collected.",
        )
        return jsonify({"error": "Monitoring sample unavailable"}), 503


@dashboard.get("/api/latency")
def api_latency():
    result = check_connectivity(
        current_app.config["CONNECTIVITY_URL"],
        current_app.config["CONNECTIVITY_TIMEOUT"],
    )
    result["timestamp"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return jsonify(result)


@dashboard.get("/api/history")
def api_history():
    settings = current_app.extensions["netguard_settings"]()
    interval = settings["refresh_interval"]
    limit = min(1800, max(1, settings["history_duration"] * 60 // interval))
    return jsonify({"samples": query_history(current_app.config["DATABASE_PATH"], limit)})


@dashboard.delete("/api/history")
def api_clear_history():
    clear_history(current_app.config["DATABASE_PATH"])
    return jsonify({"cleared": True})


@dashboard.get("/api/logs")
def api_logs():
    category = request.args.get("category", "").strip() or None
    search = request.args.get("q", "").strip()[:100] or None
    allowed = {"application", "connectivity", "interface", "monitoring", "alert"}
    if category and category not in allowed:
        return jsonify({"error": "Invalid log category"}), 400
    try:
        limit = min(500, max(1, int(request.args.get("limit", "200"))))
    except ValueError:
        return jsonify({"error": "Limit must be an integer"}), 400
    return jsonify(
        {
            "logs": query_logs(
                current_app.config["DATABASE_PATH"], limit, category, search
            )
        }
    )


@dashboard.get("/api/alerts")
def api_alerts():
    service = current_app.extensions["netguard"]
    return jsonify({"alerts": service.alerts.list()})
