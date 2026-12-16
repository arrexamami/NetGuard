import atexit
import logging
import os
from pathlib import Path

from flask import Flask, jsonify

from config import Config
from database.db import get_settings, init_db
from modules.logger import log_event
from modules.monitoring import create_monitoring_service
from routes.dashboard import dashboard
from routes.network import network
from routes.settings import settings
from routes.system import system


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    Path(app.config["DATABASE_PATH"]).parent.mkdir(parents=True, exist_ok=True)
    init_db(app.config["DATABASE_PATH"])
    app.extensions["netguard_settings"] = lambda: get_settings(
        app.config["DATABASE_PATH"]
    )
    app.extensions["netguard"] = create_monitoring_service(app)
    app.register_blueprint(dashboard)
    app.register_blueprint(network)
    app.register_blueprint(system)
    app.register_blueprint(settings)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "NetGuard"})

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(500)
    def internal_error(error):
        app.logger.error("Unhandled request error: %s", error)
        return jsonify({"error": "Internal server error"}), 500

    def shutdown_log():
        try:
            log_event(app.config["DATABASE_PATH"], "info", "application", "NetGuard stopped.")
        except Exception:
            app.logger.exception("Unable to record shutdown")

    atexit.register(shutdown_log)
    return app


app = create_app()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(
        host=os.environ.get("NETGUARD_HOST", "127.0.0.1"),
        port=int(os.environ.get("NETGUARD_PORT", "5000")),
        debug=False,
        threaded=True,
    )
