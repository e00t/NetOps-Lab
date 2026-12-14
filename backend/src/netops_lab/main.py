import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .containerlab import ContainerlabClient
from .integrations import INTEGRATIONS
from .models import FaultRequest
from .simulator import LabSimulator

app = FastAPI(title="NetOps Lab API", version="0.1.0",
              description="Safe in-memory network operations training simulator.")
origins = [origin.strip() for origin in os.getenv(
    "NETOPS_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False,
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

lab = LabSimulator()


@app.get("/health")
def health():
    return {"status": "ok", "service": "netops-lab-api"}


@app.get("/api/v1/integrations")
def integrations():
    """Return supported lab connector metadata; no external systems are contacted."""
    return INTEGRATIONS


@app.get("/api/v1/integrations/containerlab/status")
def containerlab_status():
    """Return Containerlab connection status and a sanitized lab inventory."""
    return ContainerlabClient().status()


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
