"""SCADA training API: isolated, deterministic power-grid operations."""
from __future__ import annotations

import os
import threading
from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from .grid.breakers import BreakerOperationError, CircuitBreakerBank
from .grid.power_flow import PowerFlowError, PowerGridModel
from .grid.protection import ProtectionEngine
from .netops_bridge import NetOpsSCADABridge
from .operations import AlarmManager, CommandAudit, Historian, SCADAStore

router = APIRouter(prefix="/api/v1/scada", tags=["SCADA Power Lab"])


class AcknowledgeRequest(BaseModel):
    actor: str = Field(default="local-operator", min_length=1, max_length=80)


class LoadFactorRequest(BaseModel):
    factor: float = Field(ge=0.0, le=5.0)
    actor: str = Field(default="local-operator", min_length=1, max_length=80)


_netops_snapshot_provider: Callable[[], dict[str, Any]] | None = None


def configure_netops_source(provider: Callable[[], dict[str, Any]]) -> None:
    """Register a read-only snapshot provider; the bridge never mutates NetOps."""
    global _netops_snapshot_provider
    _netops_snapshot_provider = provider


class SCADARuntime:
    """One process-local training grid and its operational records."""

    def __init__(self) -> None:
        database = os.getenv("SCADA_DB_PATH", ":memory:")
        self.store = SCADAStore(database)
        self.grid = PowerGridModel()
        self.breakers = CircuitBreakerBank(self.grid)
        self.protection = ProtectionEngine()
        self.historian = Historian(self.store)
        self.alarms = AlarmManager(self.store, self.protection)
        self.audit = CommandAudit(self.store)
        self.lock = threading.RLock()
        self.netops_bridge = NetOpsSCADABridge()

    @staticmethod
    def _historian_quality(snapshot: dict[str, Any], communications: dict[str, Any]) -> dict[str, str]:
        city_quality = {
            item["city_id"]: item["quality"]
            for item in communications.get("endpoints", [])
        }
        rank = {"GOOD": 0, "UNCERTAIN": 1, "BAD": 2}
        result: dict[str, str] = {}
        for collection in ("buses", "generators", "lines", "transformers", "loads"):
            for item in snapshot.get(collection, []):
                target_id = str(item.get("id", ""))
                if collection == "buses":
                    cities = [str(item.get("city_id", ""))]
                else:
                    cities = [
                        city for city in city_quality
                        if city.upper() in target_id.upper()
                    ]
                qualities = [city_quality[city] for city in cities if city in city_quality]
                result[target_id] = max(qualities, key=lambda value: rank[value]) if qualities else "BAD"
        return result

    def refresh(self) -> dict[str, Any]:
        snapshot = self.grid.snapshot()
        alarm_state = self.alarms.evaluate(snapshot)
        snapshot["breakers"] = self.breakers.snapshot()
        try:
            netops_snapshot = _netops_snapshot_provider() if _netops_snapshot_provider else None
        except (KeyError, RuntimeError, TypeError, ValueError):
            netops_snapshot = None
        communications = self.netops_bridge.snapshot(netops_snapshot)
        snapshot["communications"] = communications
        self.historian.record_snapshot(
            snapshot,
            quality_by_target=self._historian_quality(snapshot, communications),
        )
        snapshot["alarms"] = alarm_state["active"]
        communication_attention = communications["gateway_status"] != "connected"
        snapshot["operational_status"] = (
            "attention_required"
            if alarm_state["active"] or communication_attention
            else "normal"
        )
        return snapshot


runtime = SCADARuntime()


def _breaker_asset(breaker_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    breaker = next((item for item in runtime.breakers.snapshot() if item["id"] == breaker_id), None)
    if breaker is None:
        raise KeyError(breaker_id)
    collection = "lines" if breaker["asset_type"] == "line" else "transformers"
    asset = next((item for item in runtime.grid.snapshot()[collection] if item["id"] == breaker["asset_id"]), None)
    if asset is None:
        raise HTTPException(status_code=404, detail="Protected asset not found.")
    return breaker, asset


@router.get("/snapshot")
def scada_snapshot():
    """Return current solved electrical measurements and operational status."""
    with runtime.lock:
        try:
            return runtime.refresh()
        except (PowerFlowError, ValueError) as exc:
            raise HTTPException(status_code=503, detail=f"SCADA snapshot unavailable: {exc}") from exc


@router.get("/communications")
def communications_status():
    """Return read-only RTU communication quality derived from NetOps links."""
    with runtime.lock:
        snapshot = runtime.refresh()
        return snapshot["communications"]


@router.get("/breakers")
def list_breakers():
    with runtime.lock:
        return {"simulation_only": True, "breakers": runtime.breakers.snapshot()}


@router.post("/breakers/{breaker_id}/open")
def open_breaker(breaker_id: str, payload: AcknowledgeRequest):
    with runtime.lock:
        try:
            breaker, _ = _breaker_asset(breaker_id)
            result = runtime.breakers.open(breaker_id, reason="operator_open")
            runtime.audit.record(
                "breaker.open", target_id=breaker["asset_id"], actor=payload.actor,
                outcome="accepted", result=result,
            )
            return {"status": "accepted", "operation": result, "snapshot": runtime.refresh()}
        except KeyError as exc:
            runtime.audit.record("breaker.open", target_id=breaker_id, actor=payload.actor,
                                 outcome="rejected", reason="unknown_breaker")
            raise HTTPException(status_code=404, detail="Circuit breaker not found.") from exc
        except (BreakerOperationError, PowerFlowError) as exc:
            runtime.audit.record("breaker.open", target_id=breaker_id, actor=payload.actor,
                                 outcome="failed", reason=str(exc))
            raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/breakers/{breaker_id}/close")
def close_breaker(breaker_id: str, payload: AcknowledgeRequest):
    with runtime.lock:
        try:
            breaker, asset = _breaker_asset(breaker_id)
            if not asset["in_service"]:
                reason = "protected_asset_out_of_service"
                runtime.audit.record("breaker.close", target_id=breaker["asset_id"], actor=payload.actor,
                                     outcome="rejected", reason=reason)
                raise HTTPException(status_code=409, detail="Cannot close: protected asset is out of service.")
            operation = runtime.breakers.close(breaker_id, reason="operator_close")
            prospective = runtime.protection.evaluate(runtime.grid.snapshot())
            trips = [event for event in prospective if event.get("action") == "trip"]
            if trips:
                runtime.breakers.open(breaker_id, reason="interlock_rollback")
                reason = "protection_interlock:" + ",".join(event["target_id"] for event in trips)
                runtime.audit.record("breaker.close", target_id=breaker["asset_id"], actor=payload.actor,
                                     outcome="rejected", reason=reason, result={"rolled_back": True})
                raise HTTPException(status_code=409, detail="Close rejected by protection interlock; previous state restored.")
            runtime.audit.record("breaker.close", target_id=breaker["asset_id"], actor=payload.actor,
                                 outcome="accepted", result=operation)
            return {"status": "accepted", "operation": operation, "snapshot": runtime.refresh()}
        except KeyError as exc:
            runtime.audit.record("breaker.close", target_id=breaker_id, actor=payload.actor,
                                 outcome="rejected", reason="unknown_breaker")
            raise HTTPException(status_code=404, detail="Circuit breaker not found.") from exc
        except HTTPException:
            raise
        except (BreakerOperationError, PowerFlowError) as exc:
            runtime.audit.record("breaker.close", target_id=breaker_id, actor=payload.actor,
                                 outcome="failed", reason=str(exc))
            raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/alarms")
def list_alarms(
    state: str | None = Query(default=None, pattern="^(active|cleared)$"),
    limit: int = Query(default=100, ge=1, le=1000),
):
    with runtime.lock:
        runtime.refresh()
        return {"alarms": runtime.alarms.list_alarms(state=state, limit=limit)}


@router.post("/alarms/{alarm_id}/acknowledge")
def acknowledge_alarm(alarm_id: int, payload: AcknowledgeRequest):
    with runtime.lock:
        try:
            alarm = runtime.alarms.acknowledge(alarm_id, actor=payload.actor)
            return {"status": "acknowledged", "alarm": alarm}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail="Alarm not found.") from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/historian/series")
def historian_series(
    target_id: str = Query(min_length=1, max_length=100),
    measurement: str = Query(min_length=1, max_length=80),
    limit: int = Query(default=500, ge=1, le=5000),
    since: str | None = Query(default=None, max_length=40),
):
    with runtime.lock:
        runtime.refresh()
        try:
            points = runtime.historian.get_series(target_id, measurement, limit=limit, since=since)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {"target_id": target_id, "measurement": measurement, "points": points}


@router.get("/audit")
def command_audit(limit: int = Query(default=100, ge=1, le=1000)):
    with runtime.lock:
        return {"entries": runtime.audit.list_entries(limit=limit)}


@router.post("/loads/{load_id}/factor")
def set_load_factor(load_id: str, payload: LoadFactorRequest):
    with runtime.lock:
        try:
            result = runtime.grid.set_load_factor(load_id, payload.factor)
            runtime.audit.record(
                "load.set_factor", target_id=load_id, actor=payload.actor,
                parameters={"factor": payload.factor}, outcome="accepted", result=result,
            )
            return {"status": "accepted", "solver": result, "snapshot": runtime.refresh()}
        except KeyError as exc:
            runtime.audit.record("load.set_factor", target_id=load_id, actor=payload.actor,
                                 parameters={"factor": payload.factor}, outcome="rejected",
                                 reason="unknown_load")
            raise HTTPException(status_code=404, detail="Load not found.") from exc
        except (ValueError, PowerFlowError) as exc:
            runtime.audit.record("load.set_factor", target_id=load_id, actor=payload.actor,
                                 parameters={"factor": payload.factor}, outcome="rejected",
                                 reason=str(exc))
            raise HTTPException(status_code=422, detail=str(exc)) from exc
