from types import SimpleNamespace

import psutil

from database.db import (
    get_settings,
    init_db,
    insert_history,
    insert_log,
    query_history,
    query_logs,
    save_settings,
)
from modules.network_monitor import NetworkMonitor
from modules.system_monitor import SystemMonitor
from modules.alerts import AlertManager
from modules.connectivity import check_connectivity


def test_network_throughput_uses_counter_delta(monkeypatch):
    values = iter((0.0, 2.0))
    monkeypatch.setattr("modules.network_monitor.time.monotonic", lambda: next(values))
    counters = iter(
        [
            {"eth0": SimpleNamespace(bytes_recv=1000, bytes_sent=2000, packets_recv=10,
                                      packets_sent=20, errin=0, errout=0, dropin=0,
                                      dropout=0)},
            {"eth0": SimpleNamespace(bytes_recv=5000, bytes_sent=6000, packets_recv=30,
                                      packets_sent=50, errin=0, errout=0, dropin=0,
                                      dropout=0)},
        ]
    )
    monkeypatch.setattr(
        "modules.network_monitor.psutil.net_io_counters",
        lambda pernic=True: next(counters),
    )
    monitor = NetworkMonitor()
    first = monitor.snapshot()
    second = monitor.snapshot()
    assert first["download_bps"] is None
    assert first["upload_bps"] is None
    assert second["download_bps"] == 2000
    assert second["upload_bps"] == 2000


def test_system_monitor_reports_psutil_values(monkeypatch):
    monkeypatch.setattr(psutil, "boot_time", lambda: 1000)
    monkeypatch.setattr(psutil, "cpu_percent", lambda interval=None: 23.5)
    monkeypatch.setattr(
        psutil,
        "virtual_memory",
        lambda: SimpleNamespace(percent=45.0, total=1000, available=550),
    )
    monkeypatch.setattr(
        psutil, "disk_usage", lambda _path: SimpleNamespace(percent=60.0, total=2000, free=800)
    )
    monkeypatch.setattr("modules.system_monitor.time.time", lambda: 1000 + 93784)
    result = SystemMonitor().snapshot()
    assert result["cpu_percent"] == 23.5
    assert result["memory_available"] == 550
    assert result["disk_percent"] == 60.0
    assert result["uptime_seconds"] == 93784
    assert result["uptime_text"] == "1d 02h 03m"


def test_database_settings_history_and_logs(tmp_path):
    path = str(tmp_path / "netguard.sqlite3")
    init_db(path)
    settings = get_settings(path)
    assert settings["refresh_interval"] == 3
    save_settings(path, {"refresh_interval": 4})
    assert get_settings(path)["refresh_interval"] == 4
    insert_history(
        path,
        {
            "timestamp": "2026-01-01T00:00:00+00:00",
            "latency_ms": 10.0,
            "download_bps": 100.0,
            "upload_bps": 50.0,
            "cpu_percent": 20.0,
            "memory_percent": 30.0,
        },
    )
    insert_log(path, "warning", "connectivity", "Connection lost", "2026-01-01T00:00:01+00:00")
    assert query_history(path)[0]["download_bps"] == 100
    assert query_logs(path, category="connectivity", search="lost")[0]["level"] == "warning"
    assert query_logs(path, category="application") == []


def test_alerts_are_deduplicated_until_condition_clears():
    manager = AlertManager()
    system = {
        "cpu_percent": 92,
        "memory_percent": 40,
    }
    settings = {
        "cpu_threshold": 85,
        "ram_threshold": 90,
        "latency_threshold": 150,
    }
    connected = {"connected": True}
    assert len(manager.evaluate(system, connected, 20, settings)) == 1
    assert len(manager.evaluate(system, connected, 20, settings)) == 0
    assert len(manager.list()) == 1
    system["cpu_percent"] = 20
    assert manager.evaluate(system, connected, 20, settings) == []
    assert manager.list() == []


def test_offline_connectivity_without_latency_does_not_break_alert_evaluation():
    manager = AlertManager()
    alerts = manager.evaluate(
        {"cpu_percent": 5, "memory_percent": 20},
        {"connected": False},
        None,
        {"cpu_threshold": 85, "ram_threshold": 90, "latency_threshold": 150},
    )
    assert [alert["id"] for alert in alerts] == ["connection"]


def test_connectivity_rejects_non_public_endpoint_schemes():
    result = check_connectivity("file:///etc/passwd")
    assert result["connected"] is False
    assert result["latency_ms"] is None
    assert "public HTTP(S)" in result["error"]
