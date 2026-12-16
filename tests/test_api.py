import pytest

from app import create_app


@pytest.fixture
def app(tmp_path, monkeypatch):
    import modules.monitoring as monitoring

    monkeypatch.setattr(
        monitoring,
        "check_connectivity",
        lambda *_args, **_kwargs: {
            "connected": True,
            "latency_ms": 24.5,
            "status_code": 204,
            "error": None,
        },
    )
    instance = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": str(tmp_path / "test.sqlite3"),
            "CONNECTIVITY_URL": "https://example.test/",
        }
    )
    yield instance


@pytest.fixture
def client(app):
    return app.test_client()


def test_health_and_pages(client):
    assert client.get("/health").json == {"status": "ok", "service": "NetGuard"}
    for path in ("/", "/interfaces", "/logs", "/settings"):
        assert client.get(path).status_code == 200


def test_status_api_returns_host_metrics(client):
    response = client.get("/api/status")
    assert response.status_code == 200
    data = response.json
    assert data["status"] == "online"
    assert data["connectivity"]["latency_ms"] == 24.5
    assert isinstance(data["network"]["packets_recv"], int)
    assert 0 <= data["system"]["cpu_percent"] <= 100
    assert 0 <= data["system"]["memory_percent"] <= 100
    assert "uptime_seconds" in data["system"]


def test_network_and_interface_endpoints(client):
    assert client.get("/api/status").status_code == 200
    assert isinstance(client.get("/api/network").json["bytes_recv"], int)
    interfaces = client.get("/api/interfaces").json["interfaces"]
    assert isinstance(interfaces, list)
    if interfaces:
        assert {"name", "is_up", "addresses", "bytes_recv", "bytes_sent"} <= set(
            interfaces[0]
        )


def test_logs_history_and_alerts_are_json(client):
    assert isinstance(client.get("/api/logs").json["logs"], list)
    assert isinstance(client.get("/api/history").json["samples"], list)
    assert isinstance(client.get("/api/alerts").json["alerts"], list)
    assert client.get("/api/logs?category=not-a-category").status_code == 400
    assert client.get("/api/logs?limit=nope").status_code == 400


def test_clear_history(client):
    client.get("/api/status")
    assert len(client.get("/api/history").json["samples"]) == 1
    assert client.delete("/api/history").json == {"cleared": True}
    assert client.get("/api/history").json["samples"] == []


def test_settings_validation_and_persistence(client):
    response = client.post(
        "/api/settings",
        json={"refresh_interval": 5, "cpu_threshold": 70, "theme": "light"},
    )
    assert response.status_code == 200
    assert response.json["refresh_interval"] == 5
    assert response.json["cpu_threshold"] == 70
    assert response.json["theme"] == "light"
    assert client.get("/api/settings").json["theme"] == "light"
    assert client.post("/api/settings", json={"cpu_threshold": 101}).status_code == 400
    assert client.post("/api/settings", json={"cpu_threshold": True}).status_code == 400
    assert client.post("/api/settings", json={"theme": "neon"}).status_code == 400
    assert client.post("/api/settings", json={"unknown": 1}).status_code == 400
