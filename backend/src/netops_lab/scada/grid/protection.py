"""Deterministic educational protection evaluation for solved grid measurements.

This module evaluates steady-state load-flow measurements only. It does not
perform short-circuit studies, relay coordination, waveform analysis, or
certified protection engineering.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .breakers import CircuitBreakerBank


@dataclass(frozen=True)
class ProtectionSettings:
    """Configurable training thresholds for voltage and equipment loading."""

    undervoltage_pu: float = 0.90
    overvoltage_pu: float = 1.10
    maximum_loading_percent: float = 100.0

    def __post_init__(self) -> None:
        if not 0.0 < self.undervoltage_pu < self.overvoltage_pu:
            raise ValueError("Voltage thresholds must be positive and ordered.")
        if self.maximum_loading_percent <= 0.0:
            raise ValueError("Maximum loading must be greater than zero.")


class ProtectionEngine:
    """Evaluate relay-like conditions and execute deterministic trip requests."""

    def __init__(self, settings: ProtectionSettings | None = None) -> None:
        self.settings = settings or ProtectionSettings()

    def evaluate(self, snapshot: dict[str, Any]) -> list[dict[str, Any]]:
        """Evaluate a solved grid snapshot without mutating the grid."""
        if not snapshot.get("solver", {}).get("converged", False):
            raise ValueError("Protection evaluation requires a converged grid snapshot.")

        events: list[dict[str, Any]] = []
        for bus in snapshot.get("buses", []):
            if not bus.get("in_service", False):
                continue
            voltage = float(bus["voltage_pu"])
            if voltage < self.settings.undervoltage_pu:
                events.append({
                    "relay": "27",
                    "condition": "undervoltage",
                    "target_id": bus["id"],
                    "action": "alarm",
                    "measured": voltage,
                    "threshold": self.settings.undervoltage_pu,
                    "unit": "p.u.",
                })
            elif voltage > self.settings.overvoltage_pu:
                events.append({
                    "relay": "59",
                    "condition": "overvoltage",
                    "target_id": bus["id"],
                    "action": "alarm",
                    "measured": voltage,
                    "threshold": self.settings.overvoltage_pu,
                    "unit": "p.u.",
                })

        for asset_type, collection in (
            ("line", snapshot.get("lines", [])),
            ("transformer", snapshot.get("transformers", [])),
        ):
            for asset in collection:
                if not asset.get("in_service", False):
                    continue
                loading = float(asset["loading_percent"])
                if loading > self.settings.maximum_loading_percent:
                    events.append({
                        "relay": "51",
                        "condition": f"{asset_type}_overload",
                        "target_id": asset["id"],
                        "breaker_id": f"CB-{asset['id']}",
                        "action": "trip",
                        "measured": loading,
                        "threshold": self.settings.maximum_loading_percent,
                        "unit": "%",
                    })
        return events

    def apply_trip_requests(
        self,
        breakers: CircuitBreakerBank,
        events: list[dict[str, Any]],
        *,
        max_trips: int | None = None,
    ) -> list[dict[str, Any]]:
        """Execute relay trip events by opening their mapped breakers.

        Voltage alarms remain alarms because this model has no bus-zone
        differential protection or bus-section breakers.
        """
        if max_trips is not None and max_trips < 0:
            raise ValueError("max_trips cannot be negative.")

        requests = [event for event in events if event.get("action") == "trip"]
        if max_trips is not None:
            requests = requests[:max_trips]

        applied: list[dict[str, Any]] = []
        for event in requests:
            breaker_id = event.get("breaker_id")
            if not breaker_id:
                raise ValueError("A trip event must identify its circuit breaker.")
            operation = breakers.open(
                breaker_id,
                reason=f"protection_{event.get('condition', 'trip')}",
            )
            applied.append({
                "relay": event.get("relay"),
                "condition": event.get("condition"),
                "target_id": event.get("target_id"),
                "operation": operation,
            })
        return applied
