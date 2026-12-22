"""Additive registry for optional NetOps-Lab modules."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AddonDescriptor:
    id: str
    name: str
    role: str
    enabled: bool
    mode: str
    description: str


class AddonRegistry:
    """Reports installed modules without making the core depend on optional services."""

    def __init__(self, traffic_enabled: bool = False, detection_enabled: bool = True) -> None:
        self._addons = (
            AddonDescriptor(
                id="network-simulator",
                name="Network Operations Simulator",
                role="core",
                enabled=True,
                mode="in_memory",
                description="Existing topology, device state, faults, events, and reset.",
            ),
            AddonDescriptor(
                id="traffic-engine",
                name="Synthetic Traffic Engine",
                role="realism",
                enabled=traffic_enabled,
                mode="synthetic_internal_flows",
                description="Generates bounded flow records without opening network sockets.",
            ),
            AddonDescriptor(
                id="scada-power-lab",
                name="SCADA / Power Lab",
                role="industrial_operations",
                enabled=True,
                mode="isolated_training_grid",
                description="Five-city AC power-flow training model with breakers, alarms, historian, and operator audit.",
            ),
            AddonDescriptor(
                id="detection-engine",
                name="Detection Engine",
                role="blue",
                enabled=detection_enabled,
                mode="synthetic_flow_detection",
                description="In-memory detection rules over synthetic traffic; no automated response.",
            ),
        )

    def list(self) -> list[dict]:
        return [addon.__dict__.copy() for addon in self._addons]
