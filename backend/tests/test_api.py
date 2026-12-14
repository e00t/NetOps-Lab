from fastapi.testclient import TestClient

from netops_lab.main import app, lab

client = TestClient(app)


def setup_function():
    lab.reset()


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_topology():
    response = client.get("/api/v1/topology")
    assert response.status_code == 200
    assert len(response.json()["devices"]) == 5


def test_fault_validation():
    response = client.post("/api/v1/faults", json={
        "target_id": "srv-app", "fault_type": "packet_loss", "value": 150
    })
    assert response.status_code == 422


def test_missing_device_is_404():
    assert client.get("/api/v1/devices/unknown").status_code == 404


def test_integrations_catalog_is_informational_and_disconnected():
    response = client.get("/api/v1/integrations")
    assert response.status_code == 200
    integrations = response.json()
    assert {item["id"] for item in integrations} == {"containerlab", "gns3", "eve-ng"}
    assert all(item["status"] == "not_connected" for item in integrations)
    assert all(item["docs_url"].startswith("https://") for item in integrations)

from netops_lab.containerlab import ContainerlabClient, ContainerlabError


def test_containerlab_status_is_unconfigured_by_default(monkeypatch):
    for key in ("NETOPS_CLAB_API_URL", "NETOPS_CLAB_USERNAME", "NETOPS_CLAB_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    response = client.get("/api/v1/integrations/containerlab/status")
    assert response.status_code == 200
    assert response.json()["configured"] is False
    assert response.json()["connected"] is False
    assert response.json()["labs"] == []


def test_containerlab_rejects_remote_plain_http():
    try:
        ContainerlabClient({
            "NETOPS_CLAB_API_URL": "http://192.0.2.10:8090",
            "NETOPS_CLAB_USERNAME": "lab-user",
            "NETOPS_CLAB_PASSWORD": "not-a-real-password",
        }).status()
    except ContainerlabError as exc:
        assert "HTTPS" in str(exc)
    else:
        raise AssertionError("Remote plain HTTP must be rejected")


def test_containerlab_read_only_inventory(monkeypatch):
    client_instance = ContainerlabClient({
        "NETOPS_CLAB_API_URL": "https://lab.example.test:8090",
        "NETOPS_CLAB_USERNAME": "lab-user",
        "NETOPS_CLAB_PASSWORD": "test-password",
    })
    calls = []

    def fake_request(path, *, method="GET", payload=None, token=None):
        calls.append((path, method, payload, token))
        if path == "/login":
            return {"token": "temporary-test-token"}
        return {"labs": [{"name": "training-lab", "status": "deployed", "secret": "must-not-leak"}]}

    monkeypatch.setattr(client_instance, "_request", fake_request)
    result = client_instance.status()
    assert result["connected"] is True
    assert result["labs"] == [{"name": "training-lab", "status": "deployed"}]
    assert [call[0] for call in calls] == ["/login", "/api/v1/labs"]
    assert calls[1][1] == "GET"
    assert calls[1][3] == "temporary-test-token"
