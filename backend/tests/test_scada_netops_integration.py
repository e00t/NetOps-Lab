from fastapi.testclient import TestClient

from netops_lab.main import app, lab
from netops_lab.scada import api as scada_api

client = TestClient(app)


def setup_function():
    lab.reset()
    scada_api.runtime = scada_api.SCADARuntime()


def test_netops_link_failure_marks_rtu_communications_lost_not_power_equipment():
    before = client.get("/api/v1/scada/snapshot").json()
    original_voltage = {item["id"]: item["voltage_pu"] for item in before["buses"]}
    original_load = before["solver"]["total_load_mw"]

    fault = client.post(
        "/api/v1/faults",
        json={"target_id": "srv-app", "fault_type": "interface_down", "interface_id": "nic0"},
    )
    assert fault.status_code == 201

    after = client.get("/api/v1/scada/snapshot").json()
    assert after["communications"]["gateway_status"] == "degraded"
    assert after["communications"]["connected_rtus"] == 3
    assert all(item["voltage_pu"] == original_voltage[item["id"]] for item in after["buses"])
    assert after["solver"]["total_load_mw"] == original_load
    assert all(item["in_service"] for item in after["lines"])
    assert all(item["in_service"] for item in after["transformers"])
    series = client.get(
        "/api/v1/scada/historian/series",
        params={"target_id": "BUS-MADINAH-33", "measurement": "voltage_pu"},
    ).json()["points"]
    assert series[-1]["quality"] == "BAD"
    assert series[-1]["value"] == original_voltage["BUS-MADINAH-33"]
    assert after["communications"]["alarms"]


def test_netops_link_recovery_restores_rtu_telemetry_and_reset_restores_baseline():
    fault = client.post(
        "/api/v1/faults",
        json={"target_id": "srv-app", "fault_type": "interface_down", "interface_id": "nic0"},
    ).json()
    lost = client.get("/api/v1/scada/communications").json()
    assert lost["connected_rtus"] == 3

    resolved = client.post(f"/api/v1/faults/{fault['id']}/resolve")
    assert resolved.status_code == 200
    recovered = client.get("/api/v1/scada/communications").json()
    assert recovered["connected_rtus"] == 5
    assert all(item["quality"] == "GOOD" for item in recovered["endpoints"])

    client.post("/api/v1/faults", json={
        "target_id": "rtr-core", "fault_type": "device_down"
    })
    reset = client.post("/api/v1/lab/reset")
    assert reset.status_code == 200
    baseline = client.get("/api/v1/scada/communications").json()
    assert baseline["connected_rtus"] == 5


def test_netops_packet_loss_degrades_rtu_quality_without_electrical_trip():
    fault = client.post(
        "/api/v1/faults",
        json={"target_id": "rtr-core", "fault_type": "packet_loss", "value": 12},
    )
    assert fault.status_code == 201
    comms = client.get("/api/v1/scada/communications").json()
    assert all(item["status"] == "degraded" for item in comms["endpoints"])
    assert all(item["quality"] == "UNCERTAIN" for item in comms["endpoints"])
    snapshot = client.get("/api/v1/scada/snapshot").json()
    assert snapshot["solver"]["converged"] is True
    assert all(item["in_service"] for item in snapshot["lines"])
