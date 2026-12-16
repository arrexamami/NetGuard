from datetime import datetime, timezone
from threading import RLock

from database.db import get_settings, insert_history
from modules.alerts import AlertManager
from modules.connectivity import check_connectivity
from modules.logger import log_event
from modules.network_monitor import NetworkMonitor
from modules.system_monitor import SystemMonitor


class MonitoringService:
    def __init__(self, app):
        self.app = app
        self.network = NetworkMonitor()
        self.system = SystemMonitor()
        self.alerts = AlertManager()
        self._lock = RLock()
        self._last_connected = None
        self._last_successful_check = None
        self._interfaces = None
        self._latest = None

    def sample(self):
        with self._lock:
            timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
            network = self.network.snapshot()
            system = self.system.snapshot()
            connectivity = check_connectivity(
                self.app.config["CONNECTIVITY_URL"],
                self.app.config["CONNECTIVITY_TIMEOUT"],
            )
            if connectivity["connected"]:
                self._last_successful_check = timestamp
            interfaces = self.network.interfaces()
            fingerprint = tuple(
                sorted((item["name"], item["is_up"]) for item in interfaces)
            )
            if self._last_connected is not None and connectivity["connected"] != self._last_connected:
                state = "restored" if connectivity["connected"] else "lost"
                log_event(
                    self.app.config["DATABASE_PATH"],
                    "warning" if state == "lost" else "info",
                    "connectivity",
                    f"Internet connectivity {state}.",
                )
            self._last_connected = connectivity["connected"]
            if self._interfaces is not None and fingerprint != self._interfaces:
                log_event(
                    self.app.config["DATABASE_PATH"],
                    "info",
                    "interface",
                    "Network interface state changed.",
                )
            self._interfaces = fingerprint
            settings = get_settings(self.app.config["DATABASE_PATH"])
            new_alerts = self.alerts.evaluate(
                system, connectivity, connectivity["latency_ms"], settings
            )
            for alert in new_alerts:
                log_event(
                    self.app.config["DATABASE_PATH"],
                    "warning",
                    "alert",
                    f'{alert["title"]}: {alert["message"]}',
                )
            sample = {
                "timestamp": timestamp,
                "status": "online" if connectivity["connected"] else "offline",
                "last_successful_check": self._last_successful_check,
                "connectivity": connectivity,
                "network": network,
                "system": system,
                "interfaces": interfaces,
                "alerts": self.alerts.list(),
            }
            insert_history(
                self.app.config["DATABASE_PATH"],
                {
                    "timestamp": timestamp,
                    "latency_ms": connectivity["latency_ms"],
                    "download_bps": network["download_bps"],
                    "upload_bps": network["upload_bps"],
                    "cpu_percent": system["cpu_percent"],
                    "memory_percent": system["memory_percent"],
                },
            )
            self._latest = sample
            return sample

    def latest(self):
        return self._latest


def create_monitoring_service(app):
    service = MonitoringService(app)
    log_event(
        app.config["DATABASE_PATH"], "info", "application", "NetGuard started."
    )
    return service
