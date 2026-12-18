from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_index_loads():
    res = client.get("/")
    assert res.status_code == 200
    assert "Cloud Live Rollout Dashboard" in res.text


def test_health_ok():
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert "version" in body


def test_info_masks_secret(monkeypatch):
    monkeypatch.setenv("DEMO_API_SECRET", "koyeb_live_secret_12345")
    monkeypatch.setenv("KOYEB_REGION", "fra")
    res = client.get("/api/info")
    assert res.status_code == 200
    body = res.json()
    assert body["region"] == "fra"
    assert body["secret_status"]["configured"] is True
    assert "secret_12345" not in body["secret_status"]["preview"]
    assert body["secret_status"]["preview"].startswith("koy")


def test_info_detects_render_env(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("RENDER_SERVICE_NAME", "rollout-demo")
    monkeypatch.setenv("RENDER_INSTANCE_ID", "srv-abc123456789")
    monkeypatch.setenv("RENDER_GIT_COMMIT", "9876543210fedcba")
    res = client.get("/api/info")
    assert res.status_code == 200
    body = res.json()
    assert body["provider"] == "Render"
    assert body["environment"] == "production"
    assert body["instance_id"] == "srv-abc123456789"
    assert body["git_commit"] == "9876543"


def test_stress_and_headers():
    stress_res = client.post("/api/stress?duration_ms=60")
    assert stress_res.status_code == 200
    assert stress_res.json()["status"] == "completed"

    hdr_res = client.get("/api/headers", headers={"Authorization": "Bearer topsecret"})
    assert hdr_res.status_code == 200
    assert hdr_res.json()["headers"]["authorization"] == "<redacted>"


def test_health_toggle_and_restore():
    t1 = client.post("/api/health/toggle?unhealthy_seconds=10")
    assert t1.status_code == 200
    assert t1.json()["healthy"] is False

    h1 = client.get("/health")
    assert h1.status_code == 503

    t2 = client.post("/api/health/toggle")
    assert t2.status_code == 200
    assert t2.json()["healthy"] is True

    h2 = client.get("/health")
    assert h2.status_code == 200
