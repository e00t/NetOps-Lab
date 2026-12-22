from fastapi.testclient import TestClient

from netops_lab.main import app, lab
from netops_lab.scada import api as scada_api

client = TestClient(app)


def setup_function():
    lab.reset()
    scada_api.runtime = scada_api.SCADARuntime()


def test_scada_snapshot_exposes_five_city_solved_grid_and_breakers():
    response = client.get("/api/v1/scada/snapshot")
    assert response.status_code == 200
    body = response.json()
    assert body["simulation_only"] is True
    assert body["solver"]["converged"] is True
    assert {city["id"] for city in body["cities"]} == {
        "yanbu", "rabigh", "jeddah", "makkah", "madinah"
    }
    assert len(body["breakers"]) == 20
    assert body["operational_status"] == "normal"


def test_scada_breaker_open_and_close_are_audited():
    breaker_id = "CB-TL-110-MADINAH-YANBU"
    opened = client.post(f"/api/v1/scada/breakers/{breaker_id}/open", json={"actor": "trainee"})
    assert opened.status_code == 200
    assert opened.json()["operation"]["closed"] is False

    closed = client.post(f"/api/v1/scada/breakers/{breaker_id}/close", json={"actor": "trainee"})
    assert closed.status_code == 200
    assert closed.json()["operation"]["closed"] is True

    entries = client.get("/api/v1/scada/audit").json()["entries"]
    assert [entry["command"] for entry in entries[:2]] == ["breaker.close", "breaker.open"]
    assert all(entry["outcome"] == "accepted" for entry in entries[:2])


def test_scada_unknown_breaker_is_not_found_and_audited():
    response = client.post("/api/v1/scada/breakers/CB-UNKNOWN/open", json={})
    assert response.status_code == 404
    entries = client.get("/api/v1/scada/audit").json()["entries"]
    assert entries[0]["outcome"] == "rejected"


def test_scada_load_factor_changes_real_power_flow_and_is_audited():
    before = client.get("/api/v1/scada/snapshot").json()["solver"]["total_load_mw"]
    response = client.post(
        "/api/v1/scada/loads/LOAD-MADINAH-RESIDENTIAL/factor",
        json={"factor": 1.25, "actor": "operator"},
    )
    assert response.status_code == 200
    assert response.json()["solver"]["total_load_mw"] > before
    assert client.get("/api/v1/scada/audit").json()["entries"][0]["command"] == "load.set_factor"


def test_scada_historian_records_actual_measurements_and_validates_query():
    client.get("/api/v1/scada/snapshot")
    response = client.get(
        "/api/v1/scada/historian/series",
        params={"target_id": "BUS-MADINAH-33", "measurement": "voltage_pu"},
    )
    assert response.status_code == 200
    assert response.json()["points"][-1]["quality"] == "GOOD"
    invalid = client.get(
        "/api/v1/scada/historian/series",
        params={"target_id": "BUS-MADINAH-33", "measurement": "voltage_pu", "limit": 0},
    )
    assert invalid.status_code == 422


def test_scada_alarm_acknowledgement_reports_unknown_alarm():
    response = client.post("/api/v1/scada/alarms/999/acknowledge", json={"actor": "operator"})
    assert response.status_code == 404


def test_scada_api_rejects_invalid_load_factor_and_unknown_load():
    invalid = client.post(
        "/api/v1/scada/loads/LOAD-MADINAH-RESIDENTIAL/factor",
        json={"factor": 8},
    )
    assert invalid.status_code == 422
    missing = client.post("/api/v1/scada/loads/LOAD-UNKNOWN/factor", json={"factor": 1})
    assert missing.status_code == 404


def test_scada_alarm_state_filter_is_validated():
    response = client.get("/api/v1/scada/alarms", params={"state": "pending"})
    assert response.status_code == 422



def test_netops_link_fault_changes_rtu_quality_not_electrical_equipment():
    baseline = client.get("/api/v1/scada/snapshot").json()
    baseline_load = baseline["solver"]["total_load_mw"]
    baseline_generators = baseline["generators"]
    baseline_lines = baseline["lines"]

    fault = client.post(
        "/api/v1/faults",
        json={"target_id": "srv-app", "fault_type": "device_down"},
    )
    assert fault.status_code == 201

    after = client.get("/api/v1/scada/snapshot").json()
    communications = after["communications"]
    by_rtu = {item["rtu_id"]: item for item in communications["endpoints"]}
    assert by_rtu["RTU-RABIGH"]["quality"] == "BAD"
    assert by_rtu["RTU-MADINAH"]["quality"] == "BAD"
    assert by_rtu["RTU-JEDDAH"]["quality"] == "GOOD"
    assert by_rtu["RTU-MAKKAH"]["quality"] == "GOOD"
    assert after["operational_status"] == "attention_required"

    # A communications outage must not alter the simulated power-system state.
    assert after["solver"]["total_load_mw"] == baseline_load
    assert after["generators"] == baseline_generators
    assert after["lines"] == baseline_lines

    history = client.get(
        "/api/v1/scada/historian/series",
        params={"target_id": "BUS-RABIGH-33", "measurement": "voltage_pu"},
    )
    assert history.status_code == 200
    assert history.json()["points"][-1]["quality"] == "BAD"


def test_netops_fault_resolution_restores_rtu_communications():
    fault = client.post(
        "/api/v1/faults",
        json={"target_id": "srv-app", "fault_type": "device_down"},
    )
    assert fault.status_code == 201
    disconnected = client.get("/api/v1/scada/communications").json()
    assert disconnected["connected_rtus"] == 3

    restored = client.post(f"/api/v1/faults/{fault.json()['id']}/resolve")
    assert restored.status_code == 200
    recovered = client.get("/api/v1/scada/communications").json()
    assert recovered["connected_rtus"] == 5
    assert recovered["gateway_status"] == "connected"
    assert recovered["alarms"] == []


def test_netops_reset_restores_expected_scada_communication_state():
    fault = client.post(
        "/api/v1/faults",
        json={"target_id": "rtr-core", "fault_type": "device_down"},
    )
    assert fault.status_code == 201
    assert client.get("/api/v1/scada/communications").json()["connected_rtus"] == 0

    reset = client.post("/api/v1/lab/reset")
    assert reset.status_code == 200
    communications = client.get("/api/v1/scada/communications").json()
    assert communications["connected_rtus"] == 5
    assert communications["gateway_status"] == "connected"
