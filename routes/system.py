from flask import Blueprint, current_app, jsonify

system = Blueprint("system", __name__)


@system.get("/api/system")
def api_system():
    latest = current_app.extensions["netguard"].latest()
    if latest is None:
        return jsonify({"error": "System sample not available yet"}), 503
    return jsonify(latest["system"])
