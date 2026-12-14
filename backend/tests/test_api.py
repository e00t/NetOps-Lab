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
