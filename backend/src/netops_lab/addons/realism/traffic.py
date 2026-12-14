"""Bounded, deterministic traffic-flow simulation; never opens sockets or emits packets."""
from __future__ import annotations

import random
from datetime import UTC, datetime
from threading import Lock
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class TrafficConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: int = Field(default=2026, ge=0, le=2**31 - 1)
    flows_per_read: int = Field(default=5, ge=1, le=20)
    base_latency_ms: float = Field(default=8.0, ge=0, le=5000)
    jitter_ms: float = Field(default=2.0, ge=0, le=1000)
    base_packet_loss_percent: float = Field(default=0.2, ge=0, le=100)
    congestion_factor: float = Field(default=0.15, ge=0, le=1)


class TrafficFlow(BaseModel):
    id: str
    timestamp: datetime
    source_asset: str
    destination_asset: str
    protocol: str
    source_port: int
    destination_port: int
    packets: int
    bytes: int
    latency_ms: float
    jitter_ms: float
    packet_loss_percent: float
    simulation_only: bool = True


class TrafficEngine:
    """Produces synthetic flow records from an allowlisted in-memory asset set."""

    _services = (("TCP", 443), ("TCP", 22), ("UDP", 53), ("TCP", 8080), ("TCP", 5432))

    def __init__(self) -> None:
        self._lock = Lock()
        self._active = False
        self._config = TrafficConfig()
        self._rng = random.Random(self._config.seed)
        self._flows: list[TrafficFlow] = []

    def reset(self) -> None:
        with self._lock:
            self._active = False
            self._config = TrafficConfig()
            self._rng = random.Random(self._config.seed)
            self._flows = []

    def status(self) -> dict:
        with self._lock:
            return {
                "enabled": self._active,
                "mode": "synthetic_internal_flows",
                "simulation_only": True,
                "flows_generated": len(self._flows),
                "config": self._config.model_dump(),
            }

    def start(self, config: TrafficConfig) -> dict:
        with self._lock:
            self._config = config
            self._rng = random.Random(config.seed)
            self._active = True
            return self.status_unlocked()

    def stop(self) -> dict:
        with self._lock:
            self._active = False
            return self.status_unlocked()

    def status_unlocked(self) -> dict:
        return {
            "enabled": self._active,
            "mode": "synthetic_internal_flows",
            "simulation_only": True,
            "flows_generated": len(self._flows),
            "config": self._config.model_dump(),
        }

    def generate_flows(self, asset_ids: list[str]) -> list[dict]:
        with self._lock:
            if not self._active or len(asset_ids) < 2:
                return []
            for _ in range(self._config.flows_per_read):
                source, destination = self._rng.sample(asset_ids, 2)
                protocol, destination_port = self._rng.choice(self._services)
                packets = self._rng.randint(1, 80)
                byte_count = packets * self._rng.randint(64, 1400)
                jitter = self._rng.uniform(0, self._config.jitter_ms)
                congestion = min(1.0, packets / 100 * self._config.congestion_factor)
                latency = max(0.0, self._config.base_latency_ms + jitter + congestion * 100)
                loss = min(
                    100.0,
                    self._config.base_packet_loss_percent + congestion * 10,
                )
                self._flows.insert(0, TrafficFlow(
                    id=str(uuid4()),
                    timestamp=datetime.now(UTC),
                    source_asset=source,
                    destination_asset=destination,
                    protocol=protocol,
                    source_port=self._rng.randint(1024, 65535),
                    destination_port=destination_port,
                    packets=packets,
                    bytes=byte_count,
                    latency_ms=round(latency, 3),
                    jitter_ms=round(jitter, 3),
                    packet_loss_percent=round(loss, 3),
                ))
            self._flows = self._flows[:500]
            return [flow.model_dump(mode="json") for flow in self._flows[:self._config.flows_per_read]]

    def list_flows(self) -> list[dict]:
        with self._lock:
            return [flow.model_dump(mode="json") for flow in self._flows[:100]]
