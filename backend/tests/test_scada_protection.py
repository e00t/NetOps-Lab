import copy

import pytest

from netops_lab.scada.grid import PowerGridModel
from netops_lab.scada.grid.breakers import CircuitBreakerBank
from netops_lab.scada.grid.faults import FaultEngine, FaultInjectionError
from netops_lab.scada.grid.protection import ProtectionEngine, ProtectionSettings


def make_lab():
    grid = PowerGridModel()
    breakers = CircuitBreakerBank(grid)
    faults = FaultEngine(grid, breakers)
    return grid, breakers, faults


def test_breaker_bank_creates_a_breaker_for_each_line_and_transformer():
    grid, breakers, _ = make_lab()
    state = breakers.snapshot()

    assert len(state) == len(grid.net.line) + len(grid.net.trafo) == 20
    assert all(item["closed"] for item in state)
    assert {item["asset_type"] for item in state} == {"line", "transformer"}


def test_opening_and_closing_line_breaker_changes_power_flow():
    grid, breakers, _ = make_lab()
    before = grid.snapshot()
    breaker_id = breakers.breaker_for_asset("TL-380-MADINAH-YANBU")

    opened = breakers.open(breaker_id, reason="test")
    after_open = grid.snapshot()
    assert opened["closed"] is False
    assert next(x for x in breakers.snapshot() if x["id"] == breaker_id)["closed"] is False
    assert after_open["solver"]["converged"] is True
    assert after_open["solver"]["total_line_losses_mw"] != before["solver"]["total_line_losses_mw"]

    breakers.close(breaker_id, reason="test_restore")
    restored = grid.snapshot()
    assert next(x for x in breakers.snapshot() if x["id"] == breaker_id)["closed"] is True
    assert restored["solver"]["converged"] is True


def test_transformer_breaker_changes_topology_and_is_reversible():
    grid, breakers, _ = make_lab()
    breaker_id = breakers.breaker_for_asset("TR-MADINAH-110-33")
    breakers.open(breaker_id, reason="test_transformer_outage")
    assert next(x for x in breakers.snapshot() if x["id"] == breaker_id)["closed"] is False
    assert grid.snapshot()["solver"]["converged"] is True

    breakers.close(breaker_id, reason="test_restore")
    assert next(x for x in breakers.snapshot() if x["id"] == breaker_id)["closed"] is True


def test_fault_engine_line_outage_opens_breaker_and_recalculates_grid():
    _grid, _breakers, faults = make_lab()
    result = faults.line_outage("TL-380-MADINAH-YANBU")

    assert result["fault_type"] == "line_outage"
    assert result["grid"]["solver"]["converged"] is True
    assert result["breaker"]["closed"] is False

    restored = faults.restore_breaker(result["breaker"]["breaker_id"])
    assert restored["grid"]["solver"]["converged"] is True


def test_fault_engine_transformer_outage_opens_breaker():
    _, _, faults = make_lab()
    result = faults.transformer_outage("TR-MADINAH-110-33")

    assert result["fault_type"] == "transformer_outage"
    assert result["breaker"]["closed"] is False
    assert result["grid"]["solver"]["converged"] is True


def test_fault_engine_generator_outage_and_load_disturbance_change_physics():
    grid, _, faults = make_lab()
    before = grid.snapshot()
    generator_result = faults.generator_outage("GEN-RABIGH-01")
    assert generator_result["grid"]["solver"]["converged"] is True
    assert generator_result["grid"]["solver"]["total_line_losses_mw"] != before["solver"]["total_line_losses_mw"]

    grid.set_generator_in_service("GEN-RABIGH-01", True)
    load_result = faults.load_disturbance("LOAD-MADINAH-RESIDENTIAL", 1.4)
    assert load_result["grid"]["solver"]["total_load_mw"] > before["solver"]["total_load_mw"]


def test_slack_generator_outage_is_rejected_without_mutating_grid():
    grid, _, faults = make_lab()
    before = grid.snapshot()
    with pytest.raises(FaultInjectionError, match="reference generator"):
        faults.generator_outage("GEN-YANBU-01")
    assert grid.snapshot()["solver"] == before["solver"]


def test_protection_engine_detects_voltage_and_equipment_overload():
    grid, _, _ = make_lab()
    snapshot = copy.deepcopy(grid.snapshot())
    snapshot["buses"][0]["voltage_pu"] = 0.85
    snapshot["lines"][0]["loading_percent"] = 125.0
    snapshot["transformers"][0]["loading_percent"] = 115.0

    events = ProtectionEngine().evaluate(snapshot)
    assert any(event["relay"] == "27" and event["action"] == "alarm" for event in events)
    assert any(event["relay"] == "51" and event["condition"] == "line_overload" for event in events)
    assert any(event["relay"] == "51" and event["condition"] == "transformer_overload" for event in events)


def test_protection_engine_executes_trip_through_physical_breaker():
    grid, breakers, _ = make_lab()
    snapshot = copy.deepcopy(grid.snapshot())
    snapshot["lines"][0]["loading_percent"] = 125.0
    events = ProtectionEngine().evaluate(snapshot)
    trip = next(event for event in events if event["condition"] == "line_overload")

    applied = ProtectionEngine().apply_trip_requests(breakers, [trip])

    assert len(applied) == 1
    assert applied[0]["operation"]["closed"] is False
    breaker = next(item for item in breakers.snapshot() if item["id"] == trip["breaker_id"])
    assert breaker["closed"] is False
    assert grid.snapshot()["solver"]["converged"] is True


def test_protection_trip_limit_and_missing_breaker_are_validated():
    _grid, breakers, _ = make_lab()
    snapshot = copy.deepcopy(breakers.grid.snapshot())
    snapshot["lines"][0]["loading_percent"] = 125.0
    trip = next(
        event for event in ProtectionEngine().evaluate(snapshot)
        if event["condition"] == "line_overload"
    )

    with pytest.raises(ValueError, match="max_trips"):
        ProtectionEngine().apply_trip_requests(breakers, [trip], max_trips=-1)
    with pytest.raises(ValueError, match="identify its circuit breaker"):
        ProtectionEngine().apply_trip_requests(breakers, [{"action": "trip"}])


def test_protection_settings_validate_thresholds():
    with pytest.raises(ValueError):
        ProtectionSettings(undervoltage_pu=1.1, overvoltage_pu=0.9)
    with pytest.raises(ValueError):
        ProtectionSettings(maximum_loading_percent=0.0)


def test_protection_rejects_unsolved_snapshot():
    with pytest.raises(ValueError, match="converged"):
        ProtectionEngine().evaluate({"solver": {"converged": False}})
