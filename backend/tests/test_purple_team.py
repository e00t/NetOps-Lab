from fastapi.testclient import TestClient

from netops_lab.main import app

client = TestClient(app)


def setup_function():
    client.cookies.clear()


SCENARIO_ID = "purple-ssh-detection-validation-001"


def test_purple_scenario_is_bilingual_and_simulation_only():
    catalog = client.get("/api/v1/purple/scenarios")
    assert catalog.status_code == 200
    assert catalog.json()["simulation_only"] is True
    assert catalog.json()["scenarios"][0]["id"] == SCENARIO_ID

    detail = client.get(f"/api/v1/purple/scenarios/{SCENARIO_ID}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["simulation_only"] is True
    assert len(body["evidence"]) == 4
    assert all(item.get("message_ar") for item in body["evidence"])
    assert set(body["questions"]) == {"red_finding", "blue_detection", "validation_action"}

    blocked_closeout = client.post(f"/api/v1/purple/scenarios/{SCENARIO_ID}/closeout", json={
        "containment": "preserve_evidence_then_isolate_in_lab",
        "recovery_check": "verify_service_health_and_detection_retest",
        "report_status": "document_timeline_evidence_and_residual_risk",
    })
    assert blocked_closeout.status_code == 409


def test_purple_validation_passes_only_when_evidence_detection_and_safe_retest_match():
    result = client.post(f"/api/v1/purple/scenarios/{SCENARIO_ID}/validate", json={
        "red_finding": "RED-TEST-014",
        "blue_detection": "NET-001",
        "validation_action": "correlate_evidence_and_retest_in_isolated_range",
    })
    assert result.status_code == 200
    body = result.json()
    assert body["simulation_only"] is True
    assert body["status"] == "passed"
    assert body["score"] == 100
    assert all(body["checks"].values())
    assert body["feedback_ar"]["validation_action"].startswith("ظل التحقق")
    progress = client.get("/api/v1/progress").json()
    assert SCENARIO_ID in progress["completed_scenarios"]
    assert progress["purple_xp"] == 175
    assert progress["total_xp"] >= 175

    closeout = client.post(f"/api/v1/purple/scenarios/{SCENARIO_ID}/closeout", json={
        "containment": "preserve_evidence_then_isolate_in_lab",
        "recovery_check": "verify_service_health_and_detection_retest",
        "report_status": "document_timeline_evidence_and_residual_risk",
    })
    assert closeout.status_code == 200
    assert closeout.json()["xp_awarded"] == 75
    assert closeout.json()["status"] == "passed"
    assert client.get("/api/v1/progress").json()["purple_xp"] == 250
    repeated_closeout = client.post(f"/api/v1/purple/scenarios/{SCENARIO_ID}/closeout", json={
        "containment": "preserve_evidence_then_isolate_in_lab",
        "recovery_check": "verify_service_health_and_detection_retest",
        "report_status": "document_timeline_evidence_and_residual_risk",
    })
    assert repeated_closeout.json()["xp_awarded"] == 0
    assert client.get("/api/v1/progress").json()["purple_xp"] == 250

    report = client.get(f"/api/v1/purple/scenarios/{SCENARIO_ID}/report")
    assert report.status_code == 200
    report_body = report.json()
    assert report_body["simulation_only"] is True
    assert report_body["report_status"] == "completed"
    assert report_body["report_status_ar"] == "مكتمل"
    assert report_body["xp_awarded"] == 250
    assert [stage["stage"] for stage in report_body["timeline"]] == ["validation", "closeout"]
    assert len(report_body["evidence_references"]) == 4
    assert "not a live telemetry" in report_body["scope_note"]

    repeated = client.post(f"/api/v1/purple/scenarios/{SCENARIO_ID}/validate", json={
        "red_finding": "RED-TEST-014",
        "blue_detection": "NET-001",
        "validation_action": "correlate_evidence_and_retest_in_isolated_range",
    })
    assert repeated.json()["xp_awarded"] == 0
    assert client.get("/api/v1/progress").json()["purple_xp"] == 250


def test_purple_validation_rejects_unsafe_production_action_and_unknown_fields():
    unsafe = client.post(f"/api/v1/purple/scenarios/{SCENARIO_ID}/validate", json={
        "red_finding": "RED-TEST-014",
        "blue_detection": "NET-001",
        "validation_action": "block_source_in_production",
    })
    assert unsafe.status_code == 200
    assert unsafe.json()["status"] == "needs_review"
    assert unsafe.json()["score"] == 67
    assert unsafe.json()["checks"]["validation_action"] is False
    report = client.get(f"/api/v1/purple/scenarios/{SCENARIO_ID}/report").json()
    assert report["report_status"] == "needs_review"
    assert report["timeline"][0]["status"] == "needs_review"

    extra = client.post(f"/api/v1/purple/scenarios/{SCENARIO_ID}/validate", json={
        "red_finding": "RED-TEST-014",
        "blue_detection": "NET-001",
        "validation_action": "correlate_evidence_and_retest_in_isolated_range",
        "shell_command": "anything",
    })
    assert extra.status_code == 422


def test_unknown_purple_scenario_returns_404():
    assert client.get("/api/v1/purple/scenarios/unknown").status_code == 404
    assert client.post("/api/v1/purple/scenarios/unknown/validate", json={
        "red_finding": "x", "blue_detection": "y", "validation_action": "z"
    }).status_code == 404



def test_purple_progress_and_report_survive_browser_session_reload():
    client.cookies.clear()
    client.get("/api/v1/profile")
    cookie = client.cookies.get("netops_session")
    passed = client.post(f"/api/v1/purple/scenarios/{SCENARIO_ID}/validate", json={
        "red_finding": "RED-TEST-014",
        "blue_detection": "NET-001",
        "validation_action": "correlate_evidence_and_retest_in_isolated_range",
    })
    assert passed.status_code == 200
    assert passed.json()["xp_awarded"] == 175

    client.cookies.clear()
    client.cookies.set("netops_session", cookie)
    restored = client.get("/api/v1/progress").json()
    assert restored["purple_xp"] == 175
    report = client.get(f"/api/v1/purple/scenarios/{SCENARIO_ID}/report").json()
    assert report["report_status"] == "awaiting_closeout"
    assert report["persistence"] == "sqlite_browser_profile"
