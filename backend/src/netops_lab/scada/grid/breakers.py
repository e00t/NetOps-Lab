"""Circuit-breaker controls backed by pandapower bus-element switches.

The bank is attached to an existing :class:`PowerGridModel`. Opening or closing
a breaker changes the electrical topology used by the AC load-flow solver.
It does not connect to real equipment or external networks.
"""
from __future__ import annotations

from typing import Any

import pandapower as pp

from .power_flow import PowerFlowError, PowerGridModel


class BreakerOperationError(RuntimeError):
    """Raised when a breaker operation cannot be solved safely."""


class CircuitBreakerBank:
    """One training circuit breaker for each modelled line and transformer."""

    def __init__(self, grid: PowerGridModel) -> None:
        self.grid = grid
        self._breakers: dict[str, dict[str, Any]] = {}
        self._create_line_breakers()
        self._create_transformer_breakers()
        self.grid.solve()

    def _create_line_breakers(self) -> None:
        for asset_id, element_idx in self.grid._lines.items():
            bus_idx = int(self.grid.net.line.at[element_idx, "from_bus"])
            breaker_id = f"CB-{asset_id}"
            switch_idx = pp.create_switch(
                self.grid.net,
                bus=bus_idx,
                element=element_idx,
                et="l",
                closed=True,
                type="CB",
                name=breaker_id,
            )
            self._breakers[breaker_id] = {
                "id": breaker_id,
                "asset_id": asset_id,
                "asset_type": "line",
                "element_idx": element_idx,
                "switch_idx": switch_idx,
            }

    def _create_transformer_breakers(self) -> None:
        for asset_id, element_idx in self.grid._transformers.items():
            bus_idx = int(self.grid.net.trafo.at[element_idx, "hv_bus"])
            breaker_id = f"CB-{asset_id}"
            switch_idx = pp.create_switch(
                self.grid.net,
                bus=bus_idx,
                element=element_idx,
                et="t",
                closed=True,
                type="CB",
                name=breaker_id,
            )
            self._breakers[breaker_id] = {
                "id": breaker_id,
                "asset_id": asset_id,
                "asset_type": "transformer",
                "element_idx": element_idx,
                "switch_idx": switch_idx,
            }

    def breaker_for_asset(self, asset_id: str) -> str:
        """Return the breaker ID associated with a line or transformer."""
        for breaker_id, breaker in self._breakers.items():
            if breaker["asset_id"] == asset_id:
                return breaker_id
        raise KeyError(f"No circuit breaker is modelled for asset: {asset_id}")

    def _operate(self, breaker_id: str, closed: bool, reason: str) -> dict[str, Any]:
        if breaker_id not in self._breakers:
            raise KeyError(f"Unknown circuit breaker: {breaker_id}")

        breaker = self._breakers[breaker_id]
        switch_idx = breaker["switch_idx"]
        previous = bool(self.grid.net.switch.at[switch_idx, "closed"])
        if previous == closed:
            return {
                "breaker_id": breaker_id,
                "closed": previous,
                "changed": False,
                "reason": reason,
                "solver": self.grid.solve(),
            }

        self.grid.net.switch.at[switch_idx, "closed"] = closed
        try:
            solver = self.grid.solve()
        except PowerFlowError as exc:
            self.grid.net.switch.at[switch_idx, "closed"] = previous
            try:
                self.grid.solve()
            except PowerFlowError as rollback_exc:
                raise BreakerOperationError(
                    "Breaker operation failed and the previous grid state "
                    "could not be restored by the solver."
                ) from rollback_exc
            raise BreakerOperationError(
                f"Breaker operation rejected; previous state restored: {exc}"
            ) from exc

        return {
            "breaker_id": breaker_id,
            "closed": closed,
            "changed": True,
            "reason": reason,
            "solver": solver,
        }

    def open(self, breaker_id: str, reason: str = "operator_open") -> dict[str, Any]:
        """Open a breaker and recalculate the electrical network."""
        return self._operate(breaker_id, False, reason)

    def close(self, breaker_id: str, reason: str = "operator_close") -> dict[str, Any]:
        """Close a breaker and recalculate the electrical network."""
        return self._operate(breaker_id, True, reason)

    def snapshot(self) -> list[dict[str, Any]]:
        """Return breaker states and their associated assets."""
        result = []
        for breaker_id, breaker in self._breakers.items():
            result.append({
                "id": breaker_id,
                "asset_id": breaker["asset_id"],
                "asset_type": breaker["asset_type"],
                "closed": bool(
                    self.grid.net.switch.at[breaker["switch_idx"], "closed"]
                ),
                "in_service": bool(
                    self.grid.net.switch.at[breaker["switch_idx"], "in_service"]
                ),
            })
        return result
