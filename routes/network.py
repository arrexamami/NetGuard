from flask import Blueprint, current_app, jsonify, render_template

from modules.network_monitor import NetworkMonitor

network = Blueprint("network", __name__)


@network.get("/interfaces")
def interfaces_page():
    return render_template("interfaces.html")


@network.get("/api/network")
def api_network():
    latest = current_app.extensions["netguard"].latest()
    if latest is None:
        return jsonify({"error": "Network sample not available yet"}), 503
    return jsonify(latest["network"])


@network.get("/api/interfaces")
def api_interfaces():
    return jsonify({"interfaces": NetworkMonitor.interfaces()})
