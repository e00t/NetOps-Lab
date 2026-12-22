import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request as URLRequest
from urllib.request import urlopen

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from .addons.detection import DetectionEngine
from .addons.realism.traffic import TrafficConfig, TrafficEngine
from .addons.registry import AddonRegistry
from .containerlab import ContainerlabClient
from .integrations import INTEGRATIONS
from .missions import MissionEngine, MissionSubmission
from .models import FaultRequest, LabCommandRequest
from .purple_team import purple_progress
from .purple_team import router as purple_team_router
from .scada.api import configure_netops_source
from .scada.api import router as scada_router
from .simulator import LabSimulator
from .state_store import (
    COOKIE_MAX_AGE,
    COOKIE_NAME,
    export_profile_data,
    get_or_create_session,
    get_profile_state,
    import_profile_data,
    set_profile_state,
)

app = FastAPI(title="NetOps Lab API", version="0.1.0",
              description="Safe network operations training simulator with persistent browser-scoped learning progress.")
app.include_router(purple_team_router)
app.include_router(scada_router)
origins = [origin.strip() for origin in os.getenv(
    "NETOPS_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False,
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

lab = LabSimulator()
configure_netops_source(lab.snapshot)
missions = MissionEngine()
_default_missions = missions
_mission_engines: dict[str, MissionEngine] = {}
traffic_engine = TrafficEngine()
detection_engine = DetectionEngine()
LAB_RUNNER_URL = os.getenv("NETOPS_LAB_RUNNER_URL", "").rstrip("/")


def _mission_engine(session_hash: str) -> MissionEngine:
    # Keep the module-level engine override available for isolated unit tests.
    if missions is not _default_missions:
        return missions
    if session_hash not in _mission_engines:
        state = get_profile_state(session_hash, "missions")
        _mission_engines[session_hash] = MissionEngine.from_state(state)
    return _mission_engines[session_hash]


def _save_mission_engine(session_hash: str, engine: MissionEngine) -> None:
    if missions is _default_missions:
        set_profile_state(session_hash, "missions", engine.to_state())


@app.middleware("http")
async def browser_profile_session(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        session_hash, token, is_new = get_or_create_session(
            request.cookies.get(COOKIE_NAME)
        )
        request.state.session_hash = session_hash
        response = await call_next(request)
        if is_new:
            response.set_cookie(
                COOKIE_NAME,
                token,
                max_age=COOKIE_MAX_AGE,
                httponly=True,
                secure=os.getenv("NETOPS_COOKIE_SECURE", "false").lower() == "true",
                samesite="strict",
                path="/",
            )
        return response
    return await call_next(request)



@app.get("/health")
def health():
    return {"status": "ok", "service": "netops-lab-api"}


@app.get("/api/v1/backup")
def export_backup(request: Request):
    """Export this browser profile's saved progress without session credentials."""
    return export_profile_data(request.state.session_hash)


@app.post("/api/v1/backup/restore")
def restore_backup(payload: dict, request: Request):
    """Restore a validated personal backup into the current browser profile."""
    try:
        restored_namespaces = import_profile_data(request.state.session_hash, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    _mission_engines.pop(request.state.session_hash, None)
    return {"status": "restored", "namespaces": restored_namespaces}


@app.get("/api/v1/profile")
def browser_profile(request: Request):
    """Describe the anonymous browser profile without exposing its session token."""
    return {
        "profile_type": "anonymous_browser",
        "persistence": "sqlite",
        "recovery": "This profile is tied to this browser cookie; clearing cookies loses access.",
        "profile_scope": "single_browser",
    }


@app.get("/api/v1/integrations")
def integrations():
    """Return supported lab connector metadata; no external systems are contacted."""
    return INTEGRATIONS


@app.get("/api/v1/integrations/containerlab/status")
def containerlab_status():
    """Return Containerlab connection status and a sanitized lab inventory."""
    return ContainerlabClient().status()



@app.get("/api/v1/addons")
def addon_catalog():
    """List optional modules; unavailable integrations remain independently disabled."""
    return AddonRegistry(traffic_enabled=traffic_engine.status()["enabled"]).list()


@app.get("/api/v1/traffic/status")
def traffic_status():
    return traffic_engine.status()


@app.post("/api/v1/traffic/generator/start")
def start_traffic_generator(config: TrafficConfig):
    result = traffic_engine.start(config)
    lab.record_addon_event("traffic", "Synthetic internal traffic generation started.")
    return result


@app.post("/api/v1/traffic/generator/stop")
def stop_traffic_generator():
    result = traffic_engine.stop()
    lab.record_addon_event("traffic", "Synthetic internal traffic generation stopped.")
    return result


@app.post("/api/v1/traffic/flows/generate")
def generate_traffic_flows():
    """Generate synthetic flow records between known simulator assets only."""
    flows = traffic_engine.generate_flows(list(lab.devices))
    return {"generated": len(flows), "simulation_only": True, "flows": flows}


@app.get("/api/v1/traffic/flows")
def list_traffic_flows():
    return {"simulation_only": True, "flows": traffic_engine.list_flows()}


@app.get("/api/v1/traffic/metrics")
def traffic_metrics():
    flows = traffic_engine.list_flows()
    protocol_counts: dict[str, int] = {}
    for flow in flows:
        protocol_counts[flow["protocol"]] = protocol_counts.get(flow["protocol"], 0) + 1
    return {
        "simulation_only": True,
        "flow_count": len(flows),
        "protocol_counts": protocol_counts,
        "average_latency_ms": round(
            sum(flow["latency_ms"] for flow in flows) / len(flows), 3
        ) if flows else 0.0,
        "average_packet_loss_percent": round(
            sum(flow["packet_loss_percent"] for flow in flows) / len(flows), 3
        ) if flows else 0.0,
    }


@app.get("/api/v1/detection/rules")
def detection_rules():
    return {"simulation_only": True, "rules": detection_engine.rules()}


@app.post("/api/v1/detection/analyze")
def analyze_traffic():
    """Analyze stored synthetic flows; no network access or response actions."""
    result = detection_engine.analyze(traffic_engine.list_flows())
    return result


@app.get("/api/v1/detection/alerts")
def detection_alerts(status: str | None = None):
    if status and status not in {"new", "acknowledged", "investigating", "resolved"}:
        raise HTTPException(status_code=422, detail="Unsupported alert status.")
    return {"simulation_only": True, "alerts": detection_engine.list_alerts(status)}


@app.post("/api/v1/detection/alerts/{alert_id}/status")
def update_detection_alert(alert_id: str, payload: dict):
    status = payload.get("status")
    try:
        alert = detection_engine.update_status(alert_id, status)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")
    return alert


@app.get("/api/v1/detection/metrics")
def detection_metrics():
    return detection_engine.metrics()


@app.get("/api/v1/topology")
def topology():
    return lab.snapshot()


@app.get("/api/v1/devices")
def devices():
    return [device.model_dump(mode="json") for device in lab.devices.values()]


@app.get("/api/v1/devices/{device_id}")
def device_detail(device_id: str):
    device = lab.devices.get(device_id)
    if not device:
        raise HTTPException(status_code=404, detail="Device not found.")
    return device.model_dump(mode="json")


@app.get("/api/v1/events")
def events():
    return [event.model_dump(mode="json") for event in lab.list_events()]


@app.get("/api/v1/incidents")
def incidents():
    return [incident.model_dump(mode="json") for incident in lab.list_incidents()]


@app.post("/api/v1/faults", status_code=201)
def inject_fault(request: FaultRequest):
    try:
        return lab.inject(request).model_dump(mode="json")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/v1/faults/{fault_id}/resolve")
def resolve_fault(fault_id: str):
    fault = lab.resolve(fault_id)
    if not fault:
        raise HTTPException(status_code=404, detail="Active fault not found.")
    return {"status": "resolved", "fault_id": fault_id,
            "message": "Lab restored to baseline; all lab state was reset."}


@app.post("/api/v1/lab/reset")
def reset_lab():
    lab.reset()
    return {"status": "reset", "message": "Lab restored to baseline topology."}



@app.get("/api/v1/progress")
def learning_progress(request: Request):
    """Return durable assessment progress for the current anonymous browser profile."""
    progress = _mission_engine(request.state.session_hash).progress()
    purple = purple_progress(request.state.session_hash)
    progress["completed_scenarios"] = purple["completed_scenarios"]
    progress["total_xp"] += purple["purple_xp"]
    progress["assessments_passed"] += purple["assessments_passed"]
    progress["purple_xp"] = purple["purple_xp"]
    return progress


@app.get("/api/v1/missions")
def mission_catalog():
    """List available deterministic training assessments."""
    return missions.catalog()


@app.get("/api/v1/missions/{mission_id}")
def mission_detail(mission_id: str):
    mission = missions.get_mission(mission_id)
    if mission is None:
        raise HTTPException(status_code=404, detail="Mission not found.")
    return mission


@app.post("/api/v1/missions/{mission_id}/attempts", status_code=201)
def start_mission_attempt(mission_id: str, request: Request):
    engine = _mission_engine(request.state.session_hash)
    attempt = engine.start(mission_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="Mission not found.")
    _save_mission_engine(request.state.session_hash, engine)
    return attempt


@app.get("/api/v1/attempts/{attempt_id}")
def get_mission_attempt(attempt_id: str, request: Request):
    attempt = _mission_engine(request.state.session_hash).get_attempt(attempt_id)
    if attempt is None:
        raise HTTPException(status_code=404, detail="Attempt not found.")
    return attempt


@app.post("/api/v1/attempts/{attempt_id}/submit")
def submit_mission_attempt(attempt_id: str, submission: MissionSubmission, request: Request):
    engine = _mission_engine(request.state.session_hash)
    result = engine.submit(attempt_id, submission)
    if result is None:
        raise HTTPException(status_code=404, detail="Attempt not found.")
    if result.get("error") == "attempt_already_submitted":
        raise HTTPException(status_code=409, detail="Attempt has already been submitted.")
    _save_mission_engine(request.state.session_hash, engine)
    return result


def _lab_runner_request(path: str, payload: dict | None = None):
    if not LAB_RUNNER_URL:
        raise HTTPException(status_code=503, detail="The isolated Linux lab is not configured.")
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = URLRequest(
        f"{LAB_RUNNER_URL}{path}",
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
        method="POST" if data is not None else "GET",
    )
    try:
        with urlopen(request, timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        try:
            body = json.loads(exc.read().decode("utf-8"))
            detail = body.get("detail", "The lab runner rejected the request.")
        except (ValueError, UnicodeDecodeError):
            detail = "The lab runner rejected the request."
        raise HTTPException(status_code=exc.code, detail=detail) from exc
    except (URLError, TimeoutError, ValueError):
        raise HTTPException(status_code=503, detail="The isolated Linux lab is temporarily unavailable.") from None


@app.get("/api/v1/lab/commands")
def isolated_lab_commands():
    """List the fixed command allowlist exposed by the isolated Linux runner."""
    return _lab_runner_request("/commands")


@app.post("/api/v1/lab/command")
def execute_isolated_lab_command(request: LabCommandRequest):
    """Execute one exact allowlisted command inside the disposable Linux container."""
    return _lab_runner_request("/command", request.model_dump())


@app.post("/api/v1/lab/verify")
def verify_linux_hardening(request: Request):
    """Verify the live disposable SSH configuration before awarding challenge XP."""
    state = _lab_runner_request("/state")
    passed = bool(state.get("config_valid") and state.get("hardened"))
    engine = _mission_engine(request.state.session_hash)
    xp_awarded = engine.award_linux_hardening() if passed else 0
    _save_mission_engine(request.state.session_hash, engine)
    return {
        "passed": passed,
        "state": state,
        "xp_awarded": xp_awarded,
    }
