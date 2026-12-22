from netops_lab.scada.grid import PowerGridModel, PowerFlowError


def test_western_region_training_grid_solves_and_has_interconnected_cities():
    grid = PowerGridModel()
    state = grid.snapshot()

    assert state["simulation_only"] is True
    assert state["solver"]["converged"] is True
    assert {city["id"] for city in state["cities"]} == {
        "yanbu", "rabigh", "jeddah", "makkah", "madinah"
    }
    assert len(state["buses"]) == 15
    assert len(state["generators"]) == 3
    assert len(state["lines"]) == 10
    assert len(state["transformers"]) == 10
    assert len(state["loads"]) == 5
    assert all(0.90 < bus["voltage_pu"] < 1.10 for bus in state["buses"])


def test_increasing_city_load_changes_solved_power_flow():
    grid = PowerGridModel()
    before = grid.snapshot()
    grid.set_load_factor("LOAD-MADINAH-RESIDENTIAL", 1.5)
    after = grid.snapshot()

    assert after["solver"]["total_load_mw"] > before["solver"]["total_load_mw"]
    assert after["solver"]["total_line_losses_mw"] != before["solver"]["total_line_losses_mw"]
    assert after["solver"]["converged"] is True


def test_generator_outage_changes_power_flow_and_is_reversible():
    grid = PowerGridModel()
    before = grid.snapshot()
    grid.set_generator_in_service("GEN-RABIGH-01", False)
    outage = grid.snapshot()

    assert next(g for g in outage["generators"] if g["id"] == "GEN-RABIGH-01")["in_service"] is False
    assert outage["solver"]["converged"] is True
    assert outage["solver"]["total_line_losses_mw"] != before["solver"]["total_line_losses_mw"]

    grid.set_generator_in_service("GEN-RABIGH-01", True)
    restored = grid.snapshot()
    assert next(g for g in restored["generators"] if g["id"] == "GEN-RABIGH-01")["in_service"] is True


def test_transmission_line_outage_recalculates_grid():
    grid = PowerGridModel()
    before = grid.snapshot()
    grid.set_line_in_service("TL-380-MADINAH-YANBU", False)
    after = grid.snapshot()

    assert after["solver"]["converged"] is True
    assert next(line for line in after["lines"] if line["id"] == "TL-380-MADINAH-YANBU")["in_service"] is False
    assert after["solver"]["total_line_losses_mw"] != before["solver"]["total_line_losses_mw"]


def test_unknown_asset_and_invalid_load_factor_are_rejected():
    grid = PowerGridModel()
    try:
        grid.set_generator_in_service("GEN-NOT-FOUND", False)
    except KeyError:
        pass
    else:
        raise AssertionError("Unknown generator must be rejected.")

    try:
        grid.set_load_factor("LOAD-MADINAH-RESIDENTIAL", 6.0)
    except ValueError:
        pass
    else:
        raise AssertionError("Out-of-range load factor must be rejected.")
