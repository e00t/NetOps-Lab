"""Deterministic multi-city electrical grid model backed by pandapower.

The topology is an educational, fictionalized western-region training network.
It is not a representation of the Saudi national grid or any utility asset.
No sockets, field devices, or external services are contacted by this module.
"""
from __future__ import annotations

from typing import Any, ClassVar

import pandapower as pp


class PowerFlowError(RuntimeError):
    """Raised when the electrical load-flow solver cannot find a solution."""


class PowerGridModel:
    """Five-city transmission and distribution model with solved measurements.

    Power-flow values come from pandapower's AC Newton-Raphson solver. Frequency
    is the configured nominal system frequency (60 Hz); this load-flow model
    does not claim to calculate dynamic frequency response or transient stability.
    """

    nominal_frequency_hz = 60.0

    CITIES: ClassVar[dict[str, dict[str, str]]] = {
        "yanbu": {"name": "Yanbu", "name_ar": "ينبع"},
        "rabigh": {"name": "Rabigh", "name_ar": "رابغ"},
        "jeddah": {"name": "Jeddah", "name_ar": "جدة"},
        "makkah": {"name": "Makkah", "name_ar": "مكة المكرمة"},
        "madinah": {"name": "Madinah", "name_ar": "المدينة المنورة"},
    }

    def __init__(self) -> None:
        self.net = pp.create_empty_network(
            name="NetOps-Lab Western Region Training Grid",
            f_hz=self.nominal_frequency_hz,
            sn_mva=100.0,
        )
        self._buses: dict[str, int] = {}
        self._generators: dict[str, int] = {}
        self._lines: dict[str, int] = {}
        self._transformers: dict[str, int] = {}
        self._loads: dict[str, int] = {}
        self._load_base: dict[str, tuple[float, float]] = {}
        self._build_network()
        self.solve()

    def _bus(self, key: str, city: str, voltage_kv: float, function: str) -> int:
        idx = pp.create_bus(
            self.net,
            vn_kv=voltage_kv,
            name=f"{city}-{function}",
            type="b",
        )
        self._buses[key] = idx
        return idx

    def _line(
        self,
        line_id: str,
        from_bus: int,
        to_bus: int,
        length_km: float,
        voltage_level: str,
    ) -> None:
        # Positive-sequence parameters are representative training values.
        if voltage_level == "380":
            r, x, c, max_i = 0.025, 0.30, 12.0, 2.5
        elif voltage_level == "110":
            r, x, c, max_i = 0.08, 0.35, 10.0, 2.0
        else:
            r, x, c, max_i = 0.15, 0.40, 8.0, 1.5
        idx = pp.create_line_from_parameters(
            self.net,
            from_bus=from_bus,
            to_bus=to_bus,
            length_km=length_km,
            r_ohm_per_km=r,
            x_ohm_per_km=x,
            c_nf_per_km=c,
            max_i_ka=max_i,
            name=line_id,
        )
        self._lines[line_id] = idx

    def _transformer(
        self,
        transformer_id: str,
        hv_bus: int,
        lv_bus: int,
        rating_mva: float,
        impedance_percent: float,
    ) -> None:
        idx = pp.create_transformer_from_parameters(
            self.net,
            hv_bus=hv_bus,
            lv_bus=lv_bus,
            sn_mva=rating_mva,
            vn_hv_kv=float(self.net.bus.at[hv_bus, "vn_kv"]),
            vn_lv_kv=float(self.net.bus.at[lv_bus, "vn_kv"]),
            vk_percent=impedance_percent,
            vkr_percent=0.35,
            pfe_kw=35.0,
            i0_percent=0.08,
            shift_degree=0.0,
            name=transformer_id,
        )
        self._transformers[transformer_id] = idx

    def _generator(
        self,
        generator_id: str,
        bus: int,
        p_mw: float,
        *,
        slack: bool = False,
    ) -> None:
        idx = pp.create_gen(
            self.net,
            bus=bus,
            p_mw=p_mw,
            vm_pu=1.02 if slack else 1.01,
            name=generator_id,
            slack=slack,
            min_p_mw=0.0,
            max_p_mw=700.0 if slack else max(p_mw * 1.25, p_mw + 1.0),
            min_q_mvar=-250.0,
            max_q_mvar=250.0,
        )
        self._generators[generator_id] = idx

    def _load(self, load_id: str, bus: int, p_mw: float, q_mvar: float) -> None:
        idx = pp.create_load(
            self.net,
            bus=bus,
            p_mw=p_mw,
            q_mvar=q_mvar,
            name=load_id,
        )
        self._loads[load_id] = idx
        self._load_base[load_id] = (p_mw, q_mvar)

    def _build_network(self) -> None:
        # Three voltage levels per city: 380 kV transmission, 110 kV sub-transmission,
        # and 33 kV distribution. City and station names are illustrative.
        for city in self.CITIES:
            self._bus(f"{city}_380", city, 380.0, "transmission")
            self._bus(f"{city}_110", city, 110.0, "substation")
            self._bus(f"{city}_33", city, 33.0, "distribution")

        # Main generation station at Yanbu and additional generation at Rabigh/Jeddah.
        self._generator("GEN-YANBU-01", self._buses["yanbu_380"], 0.0, slack=True)
        self._generator("GEN-RABIGH-01", self._buses["rabigh_380"], 230.0)
        self._generator("GEN-JEDDAH-01", self._buses["jeddah_380"], 140.0)

        # 380 kV interconnected transmission ring.
        transmission = [
            ("TL-380-YANBU-RABIGH", "yanbu", "rabigh", 125.0),
            ("TL-380-RABIGH-JEDDAH", "rabigh", "jeddah", 130.0),
            ("TL-380-JEDDAH-MAKKAH", "jeddah", "makkah", 75.0),
            ("TL-380-MAKKAH-MADINAH", "makkah", "madinah", 350.0),
            ("TL-380-MADINAH-YANBU", "madinah", "yanbu", 190.0),
        ]
        for line_id, source, target, length in transmission:
            self._line(
                line_id, self._buses[f"{source}_380"],
                self._buses[f"{target}_380"], length, "380",
            )

        # Main 380/110 kV substations and 110 kV inter-city connections.
        for city in self.CITIES:
            self._transformer(
                f"TR-{city.upper()}-380-110",
                self._buses[f"{city}_380"],
                self._buses[f"{city}_110"],
                500.0,
                12.0,
            )
            self._transformer(
                f"TR-{city.upper()}-110-33",
                self._buses[f"{city}_110"],
                self._buses[f"{city}_33"],
                200.0,
                10.5,
            )

        subtransmission = [
            ("TL-110-YANBU-RABIGH", "yanbu", "rabigh", 120.0),
            ("TL-110-RABIGH-JEDDAH", "rabigh", "jeddah", 115.0),
            ("TL-110-JEDDAH-MAKKAH", "jeddah", "makkah", 80.0),
            ("TL-110-MAKKAH-MADINAH", "makkah", "madinah", 340.0),
            ("TL-110-MADINAH-YANBU", "madinah", "yanbu", 175.0),
        ]
        for line_id, source, target, length in subtransmission:
            self._line(
                line_id, self._buses[f"{source}_110"],
                self._buses[f"{target}_110"], length, "110",
            )

        # Representative distribution feeders and customer classes.
        self._load("LOAD-YANBU-INDUSTRIAL", self._buses["yanbu_33"], 155.0, 48.0)
        self._load("LOAD-RABIGH-INDUSTRIAL", self._buses["rabigh_33"], 105.0, 32.0)
        self._load("LOAD-JEDDAH-COMMERCIAL", self._buses["jeddah_33"], 145.0, 44.0)
        self._load("LOAD-MAKKAH-MIXED", self._buses["makkah_33"], 105.0, 33.0)
        self._load("LOAD-MADINAH-RESIDENTIAL", self._buses["madinah_33"], 115.0, 35.0)

    def solve(self) -> dict[str, Any]:
        """Run an AC load flow and return a compact solver status."""
        try:
            pp.runpp(
                self.net,
                algorithm="nr",
                calculate_voltage_angles=True,
                init="auto",
                max_iteration=30,
                tolerance_mva=1e-7,
                enforce_q_lims=True,
                check_connectivity=True,
                numba=False,
            )
        except Exception as exc:
            raise PowerFlowError(f"AC load flow failed: {exc}") from exc
        if not self.net.converged:
            raise PowerFlowError("AC load flow did not converge for the current grid state.")
        return {
            "converged": True,
            "algorithm": "newton_raphson",
            "frequency_hz": self.nominal_frequency_hz,
            "total_load_mw": round(float(self.net.load.p_mw.sum()), 3),
            "total_load_mvar": round(float(self.net.load.q_mvar.sum()), 3),
            "total_losses_mw": round(float(self.net.res_line.pl_mw.sum() + self.net.res_trafo.pl_mw.sum()), 3)
            if len(self.net.line) or len(self.net.trafo) else 0.0,
        }

    def set_generator_in_service(self, generator_id: str, in_service: bool) -> dict[str, Any]:
        if generator_id not in self._generators:
            raise KeyError(f"Unknown generator: {generator_id}")
        idx = self._generators[generator_id]
        self.net.gen.at[idx, "in_service"] = bool(in_service)
        return self.solve()

    def set_line_in_service(self, line_id: str, in_service: bool) -> dict[str, Any]:
        if line_id not in self._lines:
            raise KeyError(f"Unknown line: {line_id}")
        idx = self._lines[line_id]
        self.net.line.at[idx, "in_service"] = bool(in_service)
        return self.solve()

    def set_transformer_in_service(
        self, transformer_id: str, in_service: bool
    ) -> dict[str, Any]:
        if transformer_id not in self._transformers:
            raise KeyError(f"Unknown transformer: {transformer_id}")
        idx = self._transformers[transformer_id]
        self.net.trafo.at[idx, "in_service"] = bool(in_service)
        return self.solve()

    def set_load_factor(self, load_id: str, factor: float) -> dict[str, Any]:
        if load_id not in self._loads:
            raise KeyError(f"Unknown load: {load_id}")
        if not 0.0 <= factor <= 5.0:
            raise ValueError("Load factor must be between 0 and 5.")
        idx = self._loads[load_id]
        base_p, base_q = self._load_base[load_id]
        self.net.load.at[idx, "p_mw"] = base_p * factor
        self.net.load.at[idx, "q_mvar"] = base_q * factor
        return self.solve()

    def snapshot(self) -> dict[str, Any]:
        """Return solved equipment state and measurements for an HMI/API layer."""
        if not self.net.converged:
            raise PowerFlowError("Grid has no current converged solution.")

        buses = []
        for key, idx in self._buses.items():
            city, voltage = key.split("_", 1)
            buses.append({
                "id": f"BUS-{city.upper()}-{voltage.upper()}",
                "city_id": city,
                "city": self.CITIES[city]["name"],
                "city_ar": self.CITIES[city]["name_ar"],
                "voltage_level_kv": float(self.net.bus.at[idx, "vn_kv"]),
                "voltage_pu": round(float(self.net.res_bus.at[idx, "vm_pu"]), 5),
                "angle_degree": round(float(self.net.res_bus.at[idx, "va_degree"]), 4),
                "frequency_hz": self.nominal_frequency_hz,
                "in_service": bool(self.net.bus.at[idx, "in_service"]),
            })

        generators = []
        for generator_id, idx in self._generators.items():
            result = self.net.res_gen.loc[idx]
            generators.append({
                "id": generator_id,
                "in_service": bool(self.net.gen.at[idx, "in_service"]),
                "p_mw": round(float(result.p_mw), 3),
                "q_mvar": round(float(result.q_mvar), 3),
                "voltage_pu": round(float(result.vm_pu), 5),
            })

        lines = []
        for line_id, idx in self._lines.items():
            result = self.net.res_line.loc[idx]
            lines.append({
                "id": line_id,
                "in_service": bool(self.net.line.at[idx, "in_service"]),
                "p_from_mw": round(float(result.p_from_mw), 3),
                "q_from_mvar": round(float(result.q_from_mvar), 3),
                "current_ka": round(float(result.i_from_ka), 5),
                "loading_percent": round(float(result.loading_percent), 3),
            })

        transformers = []
        for transformer_id, idx in self._transformers.items():
            result = self.net.res_trafo.loc[idx]
            transformers.append({
                "id": transformer_id,
                "in_service": bool(self.net.trafo.at[idx, "in_service"]),
                "p_hv_mw": round(float(result.p_hv_mw), 3),
                "q_hv_mvar": round(float(result.q_hv_mvar), 3),
                "current_hv_ka": round(float(result.i_hv_ka), 5),
                "loading_percent": round(float(result.loading_percent), 3),
            })

        loads = []
        for load_id, idx in self._loads.items():
            result = self.net.res_load.loc[idx]
            loads.append({
                "id": load_id,
                "p_mw": round(float(result.p_mw), 3),
                "q_mvar": round(float(result.q_mvar), 3),
                "in_service": bool(self.net.load.at[idx, "in_service"]),
            })

        return {
            "model": "pandapower_ac_power_flow",
            "simulation_only": True,
            "topology_profile": "fictional_western_region_training_grid",
            "nominal_frequency_hz": self.nominal_frequency_hz,
            "solver": {
                "converged": bool(self.net.converged),
                "algorithm": "newton_raphson",
                "total_load_mw": round(float(self.net.load.p_mw.sum()), 3),
                "total_load_mvar": round(float(self.net.load.q_mvar.sum()), 3),
                "total_line_losses_mw": round(float(self.net.res_line.pl_mw.sum()), 3),
                "total_transformer_losses_mw": round(float(self.net.res_trafo.pl_mw.sum()), 3),
            },
            "cities": [
                {"id": city_id, **values} for city_id, values in self.CITIES.items()
            ],
            "buses": buses,
            "generators": generators,
            "lines": lines,
            "transformers": transformers,
            "loads": loads,
        }
