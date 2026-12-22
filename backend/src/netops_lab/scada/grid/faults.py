"""Deterministic operational fault injection for the isolated training grid.

Supported events are equipment outages and load disturbances. They are not
short-circuit waveform simulations and never communicate with real equipment.
"""
from __future__ import annotations

from typing import Any

from .breakers import CircuitBreakerBank
from .power_flow import PowerGridModel


class FaultInjectionError(ValueError):
    """Raised when a requested training fault is invalid or unsupported."""


class FaultEngine:
    """Apply reversible, deterministic operating contingencies to a power grid."""

    def __init__(self, grid: PowerGridModel, breakers: CircuitBreakerBank) -> None:
        if breakers.grid is not grid:
            raise ValueError("The breaker bank must belong to the supplied grid.")
        self.grid = grid
        self.breakers = breakers

    def line_outage(self, line_id: str) -> dict[str, Any]:
        """Simulate a line outage by opening its physical modelled breaker."""
        try:
            breaker_id = self.breakers.breaker_for_asset(line_id)
        except KeyError as exc:
            raise FaultInjectionError(str(exc)) from exc
        operation = self.breakers.open(breaker_id, reason="fault_injection_line_outage")
        return {
            "fault_type": "line_outage",
            "asset_id": line_id,
            "breaker": operation,
            "grid": self.grid.snapshot(),
        }

    def transformer_outage(self, transformer_id: str) -> dict[str, Any]:
        """Simulate a transformer outage by opening its physical breaker."""
        try:
            breaker_id = self.breakers.breaker_for_asset(transformer_id)
        except KeyError as exc:
            raise FaultInjectionError(str(exc)) from exc
        operation = self.breakers.open(
            breaker_id, reason="fault_injection_transformer_outage"
        )
        return {
            "fault_type": "transformer_outage",
            "asset_id": transformer_id,
            "breaker": operation,
            "grid": self.grid.snapshot(),
        }

    def generator_outage(self, generator_id: str) -> dict[str, Any]:
        """Trip a non-slack generator and recalculate the grid."""
        if generator_id not in self.grid._generators:
            raise FaultInjectionError(f"Unknown generator: {generator_id}")
        idx = self.grid._generators[generator_id]
        if bool(self.grid.net.gen.at[idx, "slack"]):
            raise FaultInjectionError(
                "The reference generator cannot be tripped in this stage; "
                "automatic slack reassignment is not modelled."
            )
        try:
            solver = self.grid.set_generator_in_service(generator_id, False)
        except Exception as exc:
            raise FaultInjectionError(f"Generator outage could not be solved: {exc}") from exc
        return {
            "fault_type": "generator_outage",
            "asset_id": generator_id,
            "solver": solver,
            "grid": self.grid.snapshot(),
        }

    def load_disturbance(self, load_id: str, factor: float) -> dict[str, Any]:
        """Apply a bounded load step and recalculate the electrical state."""
        try:
            solver = self.grid.set_load_factor(load_id, factor)
        except (KeyError, ValueError) as exc:
            raise FaultInjectionError(str(exc)) from exc
        except Exception as exc:
            raise FaultInjectionError(f"Load disturbance could not be solved: {exc}") from exc
        return {
            "fault_type": "load_disturbance",
            "asset_id": load_id,
            "factor": factor,
            "solver": solver,
            "grid": self.grid.snapshot(),
        }

    def restore_breaker(self, breaker_id: str) -> dict[str, Any]:
        """Restore a previously opened line/transformer breaker."""
        try:
            operation = self.breakers.close(
                breaker_id, reason="operator_supervised_restoration"
            )
        except (KeyError, RuntimeError) as exc:
            raise FaultInjectionError(str(exc)) from exc
        return {"breaker": operation, "grid": self.grid.snapshot()}
