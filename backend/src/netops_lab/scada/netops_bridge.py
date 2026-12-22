"""Read-only bridge from the NetOps lab topology to SCADA communications.

The bridge models training RTU communication paths only. It never mutates either
simulator and never changes electrical equipment state.
"""
from __future__ import annotations

from datetime import UTC, datetime
from threading import RLock
from typing import Any, Callable


# These are explicit logical training paths over the existing NetOps links.
# Multiple RTUs may share an upstream link, as in a shared communications network.
RTU_PATHS: tuple[dict[str, Any], ...] = (
    {"rtu_id": "RTU-YANBU", "city_id": "yanbu", "city": "Yanbu", "city_ar": "ينبع",
     "gateway_id": "SCADA-GW-01", "links": ("lnk-core-dist",)},
    {"rtu_id": "RTU-RABIGH", "city_id": "rabigh", "city": "Rabigh", "city_ar": "رابغ",
     "gateway_id": "SCADA-GW-01", "links": ("lnk-dist-app", "lnk-core-dist")},
    {"rtu_id": "RTU-JEDDAH", "city_id": "jeddah", "city": "Jeddah", "city_ar": "جدة",
     "gateway_id": "SCADA-GW-01", "links": ("lnk-dist-dns", "lnk-core-dist")},
    {"rtu_id": "RTU-MAKKAH", "city_id": "makkah", "city": "Makkah", "city_ar": "مكة المكرمة",
     "gateway_id": "SCADA-GW-01", "links": ("lnk-core-fw",)},
    {"rtu_id": "RTU-MADINAH", "city_id": "madinah", "city": "Madinah", "city_ar": "المدينة المنورة",
     "gateway_id": "SCADA-GW-01", "links": ("lnk-dist-app", "lnk-core-dist")},
)


class NetOpsSCADABridge:
    """Translate a read-only NetOps snapshot into SCADA RTU link quality."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._last_good: dict[str, str] = {}

    @staticmethod
    def _link_quality(link: dict[str, Any]) -> tuple[str, str, str | None]:
        if link.get("status") != "up":
            return "disconnected", "BAD", "link_down"
        loss = float(link.get("packet_loss_percent", 0.0))
        latency = float(link.get("latency_ms", 0.0))
        if loss >= 50.0 or latency >= 2000.0:
            return "degraded", "BAD", "communication_quality_critical"
        if loss >= 5.0 or latency >= 250.0:
            return "degraded", "UNCERTAIN", "communication_quality_degraded"
        return "connected", "GOOD", None

    def snapshot(self, source: dict[str, Any] | None) -> dict[str, Any]:
        now = datetime.now(UTC)
        now_text = now.isoformat()
        if not isinstance(source, dict) or not isinstance(source.get("links"), list):
            source_links: dict[str, dict[str, Any]] = {}
            source_available = False
        else:
            source_links = {
                str(item.get("id")): item
                for item in source["links"]
                if isinstance(item, dict) and item.get("id")
            }
            source_available = True

        endpoints: list[dict[str, Any]] = []
        with self._lock:
            for path in RTU_PATHS:
                dependencies = [source_links.get(link_id) for link_id in path["links"]]
                missing = [link_id for link_id, item in zip(path["links"], dependencies) if item is None]
                if not source_available or missing:
                    status, quality, reason = "disconnected", "BAD", "unknown_or_missing_link"
                else:
                    states = [self._link_quality(item) for item in dependencies if item is not None]
                    if any(item[0] == "disconnected" for item in states):
                        status, quality, reason = "disconnected", "BAD", "link_down"
                    elif any(item[1] == "BAD" for item in states):
                        status, quality, reason = "degraded", "BAD", next(
                            (item[2] for item in states if item[1] == "BAD"), None
                        )
                    elif any(item[0] == "degraded" for item in states):
                        status, quality, reason = "degraded", "UNCERTAIN", next(
                            (item[2] for item in states if item[0] == "degraded"), None
                        )
                    else:
                        status, quality, reason = "connected", "GOOD", None

                if status == "connected":
                    self._last_good[path["rtu_id"]] = now_text
                last_good_at = self._last_good.get(path["rtu_id"])
                age = (
                    max(0.0, (now - datetime.fromisoformat(last_good_at)).total_seconds())
                    if last_good_at else None
                )
                endpoints.append({
                    "rtu_id": path["rtu_id"],
                    "city_id": path["city_id"],
                    "city": path["city"],
                    "city_ar": path["city_ar"],
                    "gateway_id": path["gateway_id"],
                    "path_links": list(path["links"]),
                    "connected": status == "connected",
                    "status": status,
                    "quality": quality,
                    "reason": reason,
                    "last_good_at": last_good_at,
                    "data_age_seconds": round(age, 3) if age is not None else None,
                })

        connected = sum(item["connected"] for item in endpoints)
        alarms = [
            {
                "alarm_id": f"COMM-{item['rtu_id']}",
                "target_id": item["rtu_id"],
                "city_id": item["city_id"],
                "condition": item["reason"] or "communication_quality_degraded",
                "severity": "critical" if item["status"] == "disconnected" else "warning",
                "quality": item["quality"],
                "state": "active",
            }
            for item in endpoints
            if item["status"] != "connected"
        ]
        statuses = {item["status"] for item in endpoints}
        gateway_status = (
            "connected" if statuses == {"connected"}
            else "degraded" if "connected" in statuses or "degraded" in statuses
            else "disconnected"
        )
        return {
            "simulation_only": True,
            "source": "netops-lab-read-only-snapshot",
            "source_available": source_available,
            "gateway_id": "SCADA-GW-01",
            "gateway_status": gateway_status,
            "connected_rtus": connected,
            "total_rtus": len(endpoints),
            "endpoints": endpoints,
            "alarms": alarms,
            "observed_at": now_text,
        }
