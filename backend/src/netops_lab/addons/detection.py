"""Deterministic defensive detections over synthetic in-memory flow records only."""
from __future__ import annotations

from collections import defaultdict
from threading import Lock
from uuid import uuid4

RULES = (
    {
        "id": "NET-001",
        "name": "Administrative service exposure",
        "name_ar": "رصد حركة إلى خدمة إدارية",
        "description": "Flags synthetic TCP flows targeting SSH (22) for analyst review.",
        "description_ar": "يرصد التدفقات الافتراضية المتجهة إلى SSH على المنفذ 22 لمراجعتها.",
        "severity": "medium",
        "enabled": True,
    },
    {
        "id": "NET-002",
        "name": "Network performance degradation",
        "name_ar": "تدهور أداء الشبكة",
        "description": "Flags flows with latency above 80 ms or packet loss above 2%.",
        "description_ar": "يرصد التدفقات ذات التأخير فوق 80 مللي ثانية أو فقد الحزم فوق 2٪.",
        "severity": "high",
        "enabled": True,
    },
    {
        "id": "NET-003",
        "name": "Potential service reconnaissance",
        "name_ar": "اشتباه استطلاع الخدمات",
        "description": "Flags a source reaching at least three distinct destinations in one analysis batch.",
        "description_ar": "يرصد مصدرًا يتواصل مع ثلاث وجهات مختلفة أو أكثر ضمن دفعة تحليل واحدة.",
        "severity": "medium",
        "enabled": True,
    },
)


class DetectionEngine:
    """In-memory mini-SIEM. It consumes records; it never executes response actions."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._alerts: list[dict] = []
        self._seen: set[tuple[str, str]] = set()
        self._analyses = 0

    def reset(self) -> None:
        with self._lock:
            self._alerts = []
            self._seen = set()
            self._analyses = 0

    def rules(self) -> list[dict]:
        return [rule.copy() for rule in RULES]

    def analyze(self, flows: list[dict]) -> dict:
        with self._lock:
            batch: list[tuple[str, str, str, str]] = []
            for flow in flows[:100]:
                flow_id = str(flow.get("id", ""))
                if not flow_id or not flow.get("simulation_only", False):
                    continue
                if flow.get("protocol") == "TCP" and flow.get("destination_port") == 22:
                    batch.append(("NET-001", flow_id, "TCP traffic targets SSH (22).", "حركة TCP افتراضية تستهدف خدمة SSH على المنفذ 22."))
                if flow.get("latency_ms", 0) > 80 or flow.get("packet_loss_percent", 0) > 2:
                    batch.append(("NET-002", flow_id, "Latency or packet loss crossed the configured detection threshold.", "تجاوز زمن الاستجابة أو فقد الحزم عتبة الكشف المحددة."))

            destinations: dict[str, set[str]] = defaultdict(set)
            flow_by_source: dict[str, list[str]] = defaultdict(list)
            for flow in flows[:100]:
                if flow.get("simulation_only", False):
                    source = str(flow.get("source_asset", ""))
                    destinations[source].add(str(flow.get("destination_asset", "")))
                    flow_by_source[source].append(str(flow.get("id", "")))
            for source, targets in destinations.items():
                if source and len(targets) >= 3:
                    for flow_id in flow_by_source[source]:
                        batch.append(("NET-003", flow_id, f"Source {source} reached {len(targets)} distinct lab assets in this batch.", f"وصل المصدر {source} إلى {len(targets)} أصول مختلفة في دفعة التحليل هذه."))

            created = []
            rules = {rule["id"]: rule for rule in RULES}
            for rule_id, flow_id, evidence, evidence_ar in batch:
                key = (rule_id, flow_id)
                if key in self._seen:
                    continue
                self._seen.add(key)
                rule = rules[rule_id]
                alert = {
                    "id": str(uuid4()),
                    "rule_id": rule_id,
                    "rule_name": rule["name"],
                    "rule_name_ar": rule["name_ar"],
                    "severity": rule["severity"],
                    "status": "new",
                    "flow_id": flow_id,
                    "evidence": evidence,
                    "evidence_ar": evidence_ar,
                    "simulation_only": True,
                }
                self._alerts.insert(0, alert)
                created.append(alert.copy())
            self._alerts = self._alerts[:500]
            self._analyses += 1
            return {
                "analyzed_flows": min(len(flows), 100),
                "new_alerts": len(created),
                "total_alerts": len(self._alerts),
                "simulation_only": True,
                "alerts": created,
            }

    def list_alerts(self, status: str | None = None) -> list[dict]:
        with self._lock:
            alerts = self._alerts
            if status:
                alerts = [alert for alert in alerts if alert["status"] == status]
            return [alert.copy() for alert in alerts[:200]]

    def update_status(self, alert_id: str, status: str) -> dict | None:
        if status not in {"acknowledged", "investigating", "resolved"}:
            raise ValueError("Unsupported alert status.")
        with self._lock:
            for alert in self._alerts:
                if alert["id"] == alert_id:
                    alert["status"] = status
                    return alert.copy()
        return None

    def metrics(self) -> dict:
        with self._lock:
            counts = {state: 0 for state in ("new", "acknowledged", "investigating", "resolved")}
            severity = {"high": 0, "medium": 0, "low": 0}
            for alert in self._alerts:
                counts[alert["status"]] += 1
                severity[alert["severity"]] = severity.get(alert["severity"], 0) + 1
            return {
                "analyses": self._analyses,
                "total_alerts": len(self._alerts),
                "status_counts": counts,
                "severity_counts": severity,
                "simulation_only": True,
            }
