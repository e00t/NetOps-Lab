from fastapi.testclient import TestClient

from netops_lab import main as main_module
from netops_lab.containerlab import ContainerlabClient
from netops_lab.main import app, lab
from netops_lab.missions import MissionEngine

client = TestClient(app)


def setup_function():
    client.cookies.clear()
    lab.reset()
    main_module.traffic_engine.reset()
    main_module.detection_engine.reset()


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



def test_containerlab_status_is_unconfigured_by_default(monkeypatch):
    for key in ("NETOPS_CLAB_API_URL", "NETOPS_CLAB_USERNAME", "NETOPS_CLAB_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    response = client.get("/api/v1/integrations/containerlab/status")
    assert response.status_code == 200
    assert response.json()["configured"] is False
    assert response.json()["connected"] is False
    assert response.json()["labs"] == []


def test_containerlab_rejects_remote_plain_http():
    result = ContainerlabClient({
        "NETOPS_CLAB_API_URL": "http://192.0.2.10:8090",
        "NETOPS_CLAB_USERNAME": "lab-user",
        "NETOPS_CLAB_PASSWORD": "not-a-real-password",
    }).status()
    assert result["configured"] is True
    assert result["connected"] is False
    assert "HTTPS" in result["message"]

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


def test_assessment_progress_endpoint_reports_verified_skills(monkeypatch):
    monkeypatch.setattr(main_module, "missions", MissionEngine())
    initial = client.get("/api/v1/progress")
    assert initial.status_code == 200
    assert initial.json()["verified_skills"] == []
    assert initial.json()["total_xp"] == 0
    assert initial.json()["progress_scope"] == "persistent_browser_profile"

    started = client.post("/api/v1/missions/network-dhcp-triage-001/attempts").json()
    passed = client.post(f"/api/v1/attempts/{started['attempt_id']}/submit", json={
        "root_cause": "dhcp_scope_exhaustion",
        "affected_asset": "srv-dhcp-01",
        "containment": "preserve_dhcp_logs_expand_scope",
    })
    assert passed.json()["status"] == "passed"

    progress = client.get("/api/v1/progress").json()
    assert progress["completed_missions"] == ["network-dhcp-triage-001"]
    assert progress["verified_skills"] == ["net-basics", "net-ops"]
    assert progress["assessments_passed"] == 1
    assert progress["mission_xp"] == 100
    assert progress["total_xp"] == 100

    ssh_attempt = client.post("/api/v1/missions/soc-ssh-triage-001/attempts").json()
    ssh_result = client.post(f"/api/v1/attempts/{ssh_attempt['attempt_id']}/submit", json={
        "root_cause": "ssh_bruteforce",
        "affected_asset": "srv-app-01",
        "containment": "preserve_then_block",
    })
    assert ssh_result.json()["status"] == "passed"

    assert main_module.missions.award_linux_hardening() == 180
    combined = client.get("/api/v1/progress").json()
    assert combined["completed_missions"] == [
        "network-dhcp-triage-001", "soc-ssh-triage-001"
    ]
    assert combined["verified_skills"] == [
        "blue-detect", "blue-investigate", "blue-logs",
        "net-basics", "net-defense", "net-ops",
    ]
    assert combined["assessments_passed"] == 3
    assert combined["mission_xp"] == 220
    assert combined["linux_lab_xp"] == 180
    assert combined["total_xp"] == 400


def test_mission_catalog_and_detail():
    catalog = client.get("/api/v1/missions")
    assert catalog.status_code == 200
    assert catalog.json()[0]["id"] == "soc-ssh-triage-001"
    detail = client.get("/api/v1/missions/soc-ssh-triage-001")
    assert detail.status_code == 200
    assert len(detail.json()["evidence"]) == 5
    assert all(item.get("message_ar") for item in detail.json()["evidence"])


def test_mission_attempt_requires_correct_answers_and_is_one_shot():
    started = client.post("/api/v1/missions/soc-ssh-triage-001/attempts")
    assert started.status_code == 201
    attempt_id = started.json()["attempt_id"]

    wrong = client.post(f"/api/v1/attempts/{attempt_id}/submit", json={
        "root_cause": "dns_failure",
        "affected_asset": "srv-app-01",
        "containment": "preserve_then_block",
    })
    assert wrong.status_code == 200
    assert wrong.json()["status"] == "failed"
    assert wrong.json()["score"] == 67
    assert wrong.json()["xp_awarded"] == 0

    duplicate = client.post(f"/api/v1/attempts/{attempt_id}/submit", json={
        "root_cause": "ssh_bruteforce",
        "affected_asset": "srv-app-01",
        "containment": "preserve_then_block",
    })
    assert duplicate.status_code == 409


def test_mission_success_awards_xp_once_per_mission():
    first = client.post("/api/v1/missions/soc-ssh-triage-001/attempts").json()
    answer = {
        "root_cause": "ssh_bruteforce",
        "affected_asset": "srv-app-01",
        "containment": "preserve_then_block",
    }
    result = client.post(f"/api/v1/attempts/{first['attempt_id']}/submit", json=answer)
    assert result.status_code == 200
    assert result.json()["status"] == "passed"
    assert result.json()["score"] == 100
    assert result.json()["xp_awarded"] == 120
    assert result.json()["feedback_ar"]["root_cause"].startswith("صحيح")

    second = client.post("/api/v1/missions/soc-ssh-triage-001/attempts").json()
    repeated = client.post(f"/api/v1/attempts/{second['attempt_id']}/submit", json=answer)
    assert repeated.status_code == 200
    assert repeated.json()["status"] == "passed"
    assert repeated.json()["xp_awarded"] == 0


def test_mission_submission_rejects_unknown_fields():
    started = client.post("/api/v1/missions/soc-ssh-triage-001/attempts").json()
    result = client.post(f"/api/v1/attempts/{started['attempt_id']}/submit", json={
        "root_cause": "ssh_bruteforce",
        "affected_asset": "srv-app-01",
        "containment": "preserve_then_block",
        "command": "anything",
    })
    assert result.status_code == 422



def test_network_dhcp_mission_is_available_and_awards_its_own_xp():
    catalog = client.get("/api/v1/missions").json()
    assert {item["id"] for item in catalog} == {
        "soc-ssh-triage-001", "soc-containment-planning-001", "network-dhcp-triage-001", "network-traffic-analysis-001", "red-authorized-scope-001", "red-finding-validation-001",
        "recovery-backup-validation-001", "recovery-dr-drill-001"
    }
    detail = client.get("/api/v1/missions/network-dhcp-triage-001")
    assert detail.status_code == 200
    assert detail.json()["track"] == "network"
    assert len(detail.json()["evidence"]) == 4
    assert all(item.get("message_ar") for item in detail.json()["evidence"])

    started = client.post("/api/v1/missions/network-dhcp-triage-001/attempts")
    assert started.status_code == 201
    attempt_id = started.json()["attempt_id"]
    result = client.post(f"/api/v1/attempts/{attempt_id}/submit", json={
        "root_cause": "dhcp_scope_exhaustion",
        "affected_asset": "srv-dhcp-01",
        "containment": "preserve_dhcp_logs_expand_scope",
    })
    assert result.status_code == 200
    assert result.json()["status"] == "passed"
    assert result.json()["score"] == 100
    assert result.json()["xp_awarded"] == 100
    assert result.json()["feedback_ar"]["containment"].startswith("صحيح")


def test_red_team_scope_assessment_only_verifies_authorization_and_recon_skills(monkeypatch):
    monkeypatch.setattr(main_module, "missions", MissionEngine())
    detail = client.get("/api/v1/missions/red-authorized-scope-001")
    assert detail.status_code == 200
    assert detail.json()["track"] == "red"
    assert len(detail.json()["evidence"]) == 4
    assert any("Explicit exclusion" in item["message"] for item in detail.json()["evidence"])

    started = client.post("/api/v1/missions/red-authorized-scope-001/attempts").json()
    result = client.post(f"/api/v1/attempts/{started['attempt_id']}/submit", json={
        "root_cause": "10.40.0.0/24",
        "affected_asset": "lab-web-01",
        "containment": "confirm_window_and_passive_review",
    })
    assert result.status_code == 200
    assert result.json()["status"] == "passed"
    assert result.json()["xp_awarded"] == 110
    progress = client.get("/api/v1/progress").json()
    assert progress["verified_skills"] == ["red-discovery", "red-method"]


def test_unknown_mission_and_attempt_return_404():
    assert client.get("/api/v1/missions/unknown").status_code == 404
    assert client.post("/api/v1/missions/unknown/attempts").status_code == 404
    assert client.get("/api/v1/attempts/unknown").status_code == 404


def test_arabic_labels_are_available_for_devices_and_integrations():
    topology = client.get("/api/v1/topology")
    assert topology.status_code == 200
    devices = topology.json()["devices"]
    assert all(device.get("name_ar") and device.get("role_ar") and device.get("site_ar") for device in devices)
    assert all(
        interface.get("name_ar")
        for device in devices
        for interface in device["interfaces"]
    )

    integrations = client.get("/api/v1/integrations")
    assert integrations.status_code == 200
    assert all(item.get("summary_ar") for item in integrations.json())
    assert all(item.get("capabilities_ar") for item in integrations.json())


def test_isolated_lab_is_explicitly_unavailable_without_runner(monkeypatch):
    monkeypatch.setattr(main_module, "LAB_RUNNER_URL", "")
    assert client.get("/api/v1/lab/commands").status_code == 503
    assert client.post("/api/v1/lab/command", json={"command": "whoami"}).status_code == 503


def test_lab_command_request_rejects_unknown_fields():
    response = client.post("/api/v1/lab/command", json={"command": "whoami", "shell": True})
    assert response.status_code == 422


def test_linux_hardening_verification_requires_valid_runner_state_and_awards_once(monkeypatch):
    monkeypatch.setattr(main_module, "missions", MissionEngine())
    states = iter([
        {"config_valid": False, "hardened": False},
        {"config_valid": True, "hardened": True},
        {"config_valid": True, "hardened": True},
    ])
    monkeypatch.setattr(main_module, "_lab_runner_request", lambda path: next(states))

    failed = client.post("/api/v1/lab/verify")
    assert failed.status_code == 200
    assert failed.json()["passed"] is False
    assert failed.json()["xp_awarded"] == 0

    passed = client.post("/api/v1/lab/verify")
    assert passed.status_code == 200
    assert passed.json()["passed"] is True
    assert passed.json()["xp_awarded"] == 180

    repeated = client.post("/api/v1/lab/verify")
    assert repeated.status_code == 200
    assert repeated.json()["passed"] is True
    assert repeated.json()["xp_awarded"] == 0


def test_simulated_events_and_incidents_include_arabic_descriptions():
    response = client.post("/api/v1/faults", json={
        "target_id": "srv-app", "fault_type": "device_down"
    })
    assert response.status_code == 201

    events = client.get("/api/v1/events").json()
    incidents = client.get("/api/v1/incidents").json()
    assert any(event.get("message_ar") for event in events)
    assert incidents[0].get("title_ar")
    assert incidents[0].get("description_ar")



def test_addon_catalog_keeps_optional_modules_independent():
    response = client.get("/api/v1/addons")
    assert response.status_code == 200
    addons = {item["id"]: item for item in response.json()}
    assert addons["network-simulator"]["enabled"] is True
    assert addons["traffic-engine"]["enabled"] is False
    assert addons["detection-engine"]["enabled"] is True


def test_synthetic_traffic_is_bounded_internal_and_does_not_change_topology():
    before = client.get("/api/v1/topology").json()
    started = client.post("/api/v1/traffic/generator/start", json={
        "seed": 77,
        "flows_per_read": 4,
        "base_latency_ms": 12,
        "jitter_ms": 3,
        "base_packet_loss_percent": 0.5,
        "congestion_factor": 0.2,
    })
    assert started.status_code == 200
    assert started.json()["simulation_only"] is True
    assert started.json()["enabled"] is True

    generated = client.post("/api/v1/traffic/flows/generate")
    assert generated.status_code == 200
    body = generated.json()
    assert body["generated"] == 4
    assert body["simulation_only"] is True
    for flow in body["flows"]:
        assert flow["source_asset"] in {device["id"] for device in before["devices"]}
        assert flow["destination_asset"] in {device["id"] for device in before["devices"]}
        assert flow["source_asset"] != flow["destination_asset"]
        assert flow["protocol"] in {"TCP", "UDP"}
        assert flow["simulation_only"] is True
        assert 0 <= flow["latency_ms"] <= 5000
        assert 0 <= flow["packet_loss_percent"] <= 100

    after = client.get("/api/v1/topology").json()
    assert after == before
    traffic_events = [event for event in client.get("/api/v1/events").json() if event["category"] == "traffic"]
    assert traffic_events
    assert all(event["message_ar"] for event in traffic_events)


def test_stopping_traffic_engine_prevents_additional_flow_generation():
    client.post("/api/v1/traffic/generator/start", json={"seed": 1, "flows_per_read": 2})
    first = client.post("/api/v1/traffic/flows/generate").json()
    assert first["generated"] == 2

    stopped = client.post("/api/v1/traffic/generator/stop")
    assert stopped.status_code == 200
    assert stopped.json()["enabled"] is False
    second = client.post("/api/v1/traffic/flows/generate").json()
    assert second["generated"] == 0
    assert len(client.get("/api/v1/traffic/flows").json()["flows"]) == 2


def test_traffic_configuration_rejects_unknown_and_unsafe_values():
    unknown = client.post("/api/v1/traffic/generator/start", json={
        "seed": 1, "shell_command": "ping 8.8.8.8"
    })
    assert unknown.status_code == 422
    excessive = client.post("/api/v1/traffic/generator/start", json={
        "flows_per_read": 100000
    })
    assert excessive.status_code == 422


def test_traffic_metrics_are_read_only_and_report_simulated_records():
    client.post("/api/v1/traffic/generator/start", json={"seed": 5, "flows_per_read": 3})
    client.post("/api/v1/traffic/flows/generate")
    metrics = client.get("/api/v1/traffic/metrics")
    assert metrics.status_code == 200
    assert metrics.json()["simulation_only"] is True
    assert metrics.json()["flow_count"] == 3
    assert sum(metrics.json()["protocol_counts"].values()) == 3



def test_detection_rules_are_documented_and_simulation_only():
    response = client.get("/api/v1/detection/rules")
    assert response.status_code == 200
    rules = response.json()["rules"]
    assert {rule["id"] for rule in rules} == {"NET-001", "NET-002", "NET-003"}
    assert all(rule["enabled"] for rule in rules)


def test_detection_engine_flags_ssh_and_deduplicates_alerts():
    client.post("/api/v1/traffic/generator/start", json={"seed": 2, "flows_per_read": 20})
    client.post("/api/v1/traffic/flows/generate")
    flows = client.get("/api/v1/traffic/flows").json()["flows"]
    assert flows
    response = client.post("/api/v1/detection/analyze")
    assert response.status_code == 200
    assert response.json()["simulation_only"] is True
    assert response.json()["analyzed_flows"] == len(flows)
    first_ids = {alert["id"] for alert in response.json()["alerts"]}
    again = client.post("/api/v1/detection/analyze")
    assert again.status_code == 200
    assert again.json()["new_alerts"] == 0
    assert {alert["id"] for alert in client.get("/api/v1/detection/alerts").json()["alerts"]} == first_ids


def test_detection_engine_ignores_non_synthetic_records():
    result = main_module.detection_engine.analyze([{
        "id": "external-1", "protocol": "TCP", "destination_port": 22,
        "latency_ms": 500, "packet_loss_percent": 90,
        "source_asset": "outside", "destination_asset": "outside-2",
        "simulation_only": False,
    }])
    assert result["new_alerts"] == 0
    assert client.get("/api/v1/detection/alerts").json()["alerts"] == []


def test_detection_alert_lifecycle_and_invalid_status():
    client.post("/api/v1/traffic/generator/start", json={"seed": 77, "flows_per_read": 20})
    client.post("/api/v1/traffic/flows/generate")
    client.post("/api/v1/detection/analyze")
    alerts = client.get("/api/v1/detection/alerts").json()["alerts"]
    assert alerts
    alert_id = alerts[0]["id"]
    updated = client.post(f"/api/v1/detection/alerts/{alert_id}/status", json={"status": "investigating"})
    assert updated.status_code == 200
    assert updated.json()["status"] == "investigating"
    invalid = client.post(f"/api/v1/detection/alerts/{alert_id}/status", json={"status": "execute_shell"})
    assert invalid.status_code == 422
    metrics = client.get("/api/v1/detection/metrics").json()
    assert metrics["simulation_only"] is True
    assert metrics["status_counts"]["investigating"] == 1


def test_red_finding_validation_reports_only_confirmed_evidence(monkeypatch):
    monkeypatch.setattr(main_module, "missions", MissionEngine())
    detail = client.get("/api/v1/missions/red-finding-validation-001")
    assert detail.status_code == 200
    assert detail.json()["track"] == "red"
    assert len(detail.json()["evidence"]) == 4
    assert all(item.get("message_ar") for item in detail.json()["evidence"])
    assert any("not independently confirmed" in item["message"] for item in detail.json()["evidence"])

    started = client.post("/api/v1/missions/red-finding-validation-001/attempts").json()
    result = client.post(f"/api/v1/attempts/{started['attempt_id']}/submit", json={
        "root_cause": "directory_listing_confirmed",
        "affected_asset": "lab-web-01_https_443",
        "containment": "document_evidence_confidence_and_remediation",
    })
    assert result.status_code == 200
    assert result.json()["status"] == "passed"
    assert result.json()["score"] == 100
    assert result.json()["xp_awarded"] == 155
    progress = client.get("/api/v1/progress").json()
    assert progress["verified_skills"] == ["red-report", "red-validation"]
    assert progress["mission_xp"] == 155


def test_soc_containment_assessment_preserves_evidence_and_verifies_skill(monkeypatch):
    monkeypatch.setattr(main_module, "missions", MissionEngine())
    detail = client.get("/api/v1/missions/soc-containment-planning-001")
    assert detail.status_code == 200
    assert detail.json()["track"] == "blue"
    assert len(detail.json()["evidence"]) == 4
    assert all(item.get("message_ar") for item in detail.json()["evidence"])
    assert any("forensic" in item["message"].lower() for item in detail.json()["evidence"])

    started = client.post("/api/v1/missions/soc-containment-planning-001/attempts").json()
    result = client.post(f"/api/v1/attempts/{started['attempt_id']}/submit", json={
        "root_cause": "suspicious_script_execution",
        "affected_asset": "ws-fin-04",
        "containment": "collect_evidence_then_isolate_endpoint",
    })
    assert result.status_code == 200
    assert result.json()["status"] == "passed"
    assert result.json()["score"] == 100
    assert result.json()["xp_awarded"] == 150
    progress = client.get("/api/v1/progress").json()
    assert progress["verified_skills"] == ["blue-contain"]
    assert progress["mission_xp"] == 150


def test_synthetic_traffic_analysis_assesses_tcp_path_and_verifies_packet_skill(monkeypatch):
    monkeypatch.setattr(main_module, "missions", MissionEngine())
    detail = client.get("/api/v1/missions/network-traffic-analysis-001")
    assert detail.status_code == 200
    assert detail.json()["track"] == "network"
    assert len(detail.json()["evidence"]) == 4
    assert all(item.get("message_ar") for item in detail.json()["evidence"])
    assert any("TCP/443" in item["message"] for item in detail.json()["evidence"])

    started = client.post("/api/v1/missions/network-traffic-analysis-001/attempts").json()
    result = client.post(f"/api/v1/attempts/{started['attempt_id']}/submit", json={
        "root_cause": "tcp_app_path_degradation",
        "affected_asset": "srv-app-01_tcp_443",
        "containment": "compare_hop_metrics_and_interface_counters",
    })
    assert result.status_code == 200
    assert result.json()["status"] == "passed"
    assert result.json()["score"] == 100
    assert result.json()["xp_awarded"] == 140
    progress = client.get("/api/v1/progress").json()
    assert progress["verified_skills"] == ["net-packet"]
    assert progress["mission_xp"] == 140


def test_recovery_assessment_requires_verified_backup_and_staged_restore(monkeypatch):
    monkeypatch.setattr(main_module, "missions", MissionEngine())
    detail = client.get("/api/v1/missions/recovery-backup-validation-001")
    assert detail.status_code == 200
    assert detail.json()["track"] == "recovery"
    assert len(detail.json()["evidence"]) == 4
    assert any("integrity status is UNKNOWN" in item["message"] for item in detail.json()["evidence"])

    started = client.post("/api/v1/missions/recovery-backup-validation-001/attempts").json()
    result = client.post(f"/api/v1/attempts/{started['attempt_id']}/submit", json={
        "root_cause": "bk-files-014",
        "affected_asset": "srv-files-01",
        "containment": "verify_manifest_then_restore_to_isolated_staging",
    })
    assert result.status_code == 200
    assert result.json()["status"] == "passed"
    assert result.json()["xp_awarded"] == 130
    progress = client.get("/api/v1/progress").json()
    assert progress["verified_skills"] == ["rec-backup", "rec-integrity", "rec-restore"]


def test_disaster_recovery_drill_assesses_rto_rpo_dependencies_and_cutover(monkeypatch):
    monkeypatch.setattr(main_module, "missions", MissionEngine())
    detail = client.get("/api/v1/missions/recovery-dr-drill-001")
    assert detail.status_code == 200
    assert detail.json()["track"] == "recovery"
    assert len(detail.json()["evidence"]) == 4
    assert any("RTO 60 minutes; RPO 15 minutes" in item["message"] for item in detail.json()["evidence"])

    started = client.post("/api/v1/missions/recovery-dr-drill-001/attempts").json()
    result = client.post(f"/api/v1/attempts/{started['attempt_id']}/submit", json={
        "root_cause": "maximum_acceptable_data_loss_15m",
        "affected_asset": "srv-db-01",
        "containment": "restore_network_database_app_validate_then_approved_cutover",
    })
    assert result.status_code == 200
    assert result.json()["status"] == "passed"
    assert result.json()["score"] == 100
    assert result.json()["xp_awarded"] == 160
    assert client.get("/api/v1/progress").json()["verified_skills"] == ["rec-drill"]



def test_anonymous_browser_profile_persists_mission_progress_and_isolates_other_browsers():
    profile = client.get("/api/v1/profile")
    assert profile.status_code == 200
    assert profile.json()["profile_type"] == "anonymous_browser"
    cookie = client.cookies.get("netops_session")
    assert cookie
    assert "httponly" in profile.headers.get("set-cookie", "").lower()
    assert "samesite=strict" in profile.headers.get("set-cookie", "").lower()

    started = client.post("/api/v1/missions/network-dhcp-triage-001/attempts").json()
    result = client.post(f"/api/v1/attempts/{started['attempt_id']}/submit", json={
        "root_cause": "dhcp_scope_exhaustion",
        "affected_asset": "srv-dhcp-01",
        "containment": "preserve_dhcp_logs_expand_scope",
    })
    assert result.json()["status"] == "passed"
    assert client.get("/api/v1/progress").json()["mission_xp"] == 100

    # Simulate a fresh API process: discard only the in-process engine cache.
    main_module._mission_engines.clear()
    client.cookies.clear()
    client.cookies.set("netops_session", cookie)
    restored = client.get("/api/v1/progress").json()
    assert restored["completed_missions"] == ["network-dhcp-triage-001"]
    assert restored["mission_xp"] == 100

    # A second browser receives a separate profile with no inherited progress.
    client.cookies.clear()
    other_profile = client.get("/api/v1/profile")
    assert other_profile.status_code == 200
    assert client.get("/api/v1/progress").json()["mission_xp"] == 0
