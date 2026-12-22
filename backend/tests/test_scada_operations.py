import copy

import pytest

from netops_lab.scada.grid import PowerGridModel
from netops_lab.scada.operations import AlarmManager, CommandAudit, Historian, SCADAStore


def make_snapshot():
    return PowerGridModel().snapshot()


def test_historian_records_only_real_values_from_converged_snapshot():
    store = SCADAStore()
    historian = Historian(store)
    snapshot = make_snapshot()

    result = historian.record_snapshot(snapshot)

    assert result["sample_count"] > 0
    latest = historian.latest("BUS-MADINAH-33", "voltage_pu")
    assert latest is not None
    assert latest["value"] == next(
        bus["voltage_pu"] for bus in snapshot["buses"] if bus["id"] == "BUS-MADINAH-33"
    )
    assert latest["unit"] == "p.u."
    assert latest["quality"] == "GOOD"
    store.close()


def test_historian_series_is_chronological_and_limit_is_validated():
    store = SCADAStore()
    historian = Historian(store)
    snapshot = make_snapshot()

    first = historian.record_snapshot(snapshot)
    second = historian.record_snapshot(snapshot)
    series = historian.get_series("BUS-YANBU-380", "voltage_pu", limit=2)

    assert len(series) == 2
    assert series[0]["recorded_at"] == first["recorded_at"]
    assert series[1]["recorded_at"] == second["recorded_at"]
    with pytest.raises(ValueError, match="between 1 and 5000"):
        historian.get_series("BUS-YANBU-380", "voltage_pu", limit=0)
    store.close()


def test_historian_rejects_unconverged_or_non_finite_measurements():
    store = SCADAStore()
    historian = Historian(store)
    with pytest.raises(ValueError, match="converged"):
        historian.record_snapshot({"solver": {"converged": False}})

    snapshot = make_snapshot()
    snapshot["buses"][0]["voltage_pu"] = float("nan")
    with pytest.raises(ValueError, match="Non-finite"):
        historian.record_snapshot(snapshot)
    store.close()


def test_alarm_manager_raises_acknowledges_and_clears_alarm():
    store = SCADAStore()
    alarms = AlarmManager(store)
    normal = make_snapshot()
    stressed = copy.deepcopy(normal)
    stressed["buses"][0]["voltage_pu"] = 0.85

    raised = alarms.evaluate(stressed)
    assert len(raised["raised"]) == 1
    alarm_id = raised["raised"][0]["alarm_id"]
    assert raised["active"][0]["state"] == "active"
    assert raised["active"][0]["severity"] == "warning"

    acknowledged = alarms.acknowledge(alarm_id, actor="operator")
    assert acknowledged["acknowledged_by"] == "operator"
    assert acknowledged["acknowledged_at"] is not None

    still_active = alarms.evaluate(stressed)
    assert still_active["raised"] == []
    assert still_active["active"][0]["acknowledged_by"] == "operator"

    cleared = alarms.evaluate(normal)
    assert len(cleared["cleared"]) == 1
    assert alarms.list_alarms(state="active") == []
    assert alarms.list_alarms(state="cleared")[0]["cleared_at"] is not None
    assert [event["event_type"] for event in alarms.events(alarm_id)] == [
        "raised", "acknowledged", "cleared"
    ]
    store.close()


def test_alarm_manager_reactivates_cleared_alarm_and_resets_acknowledgement():
    store = SCADAStore()
    alarms = AlarmManager(store)
    normal = make_snapshot()
    stressed = copy.deepcopy(normal)
    stressed["lines"][0]["loading_percent"] = 125.0

    first = alarms.evaluate(stressed)["raised"][0]
    alarms.acknowledge(first["alarm_id"])
    alarms.evaluate(normal)
    second = alarms.evaluate(stressed)

    assert len(second["raised"]) == 1
    active = alarms.list_alarms(state="active")[0]
    assert active["alarm_id"] == first["alarm_id"]
    assert active["acknowledged_at"] is None
    assert [event["event_type"] for event in alarms.events(first["alarm_id"])] == [
        "raised", "acknowledged", "cleared", "re-raised"
    ]
    store.close()


def test_alarm_manager_rejects_unknown_or_cleared_acknowledgements():
    store = SCADAStore()
    alarms = AlarmManager(store)
    with pytest.raises(KeyError, match="Unknown alarm"):
        alarms.acknowledge(999)

    stressed = make_snapshot()
    stressed["buses"][0]["voltage_pu"] = 0.85
    alarm_id = alarms.evaluate(stressed)["raised"][0]["alarm_id"]
    alarms.evaluate(make_snapshot())
    with pytest.raises(ValueError, match="Only active"):
        alarms.acknowledge(alarm_id)
    with pytest.raises(ValueError, match="cannot be empty"):
        alarms.acknowledge(1, actor=" ")
    store.close()


def test_command_audit_records_accepted_rejected_and_failed_attempts():
    store = SCADAStore()
    audit = CommandAudit(store)
    audit.record(
        "breaker.open",
        target_id="CB-TL-380-MADINAH-YANBU",
        parameters={"reason": "operator_test"},
        outcome="accepted",
        result={"closed": False},
    )
    audit.record(
        "breaker.close",
        target_id="CB-TL-380-MADINAH-YANBU",
        outcome="rejected",
        reason="interlock_not_satisfied",
    )
    audit.record(
        "fault.inject",
        target_id="TL-UNKNOWN",
        outcome="failed",
        reason="unknown_asset",
    )

    entries = audit.list_entries(limit=3)
    assert [entry["outcome"] for entry in entries] == ["failed", "rejected", "accepted"]
    assert entries[0]["reason"] == "unknown_asset"
    assert entries[2]["parameters"] == {"reason": "operator_test"}
    assert entries[2]["result"] == {"closed": False}
    store.close()


def test_command_audit_validates_input_and_limit():
    store = SCADAStore()
    audit = CommandAudit(store)
    with pytest.raises(ValueError, match="Command name"):
        audit.record(" ", outcome="accepted")
    with pytest.raises(ValueError, match="Outcome"):
        audit.record("test.command", outcome="unknown")
    with pytest.raises(ValueError, match="between 1 and 1000"):
        audit.list_entries(limit=0)
    store.close()


def test_sqlite_store_can_persist_records_when_a_local_path_is_supplied(tmp_path):
    database = tmp_path / "scada" / "training.sqlite3"
    store = SCADAStore(database)
    audit = CommandAudit(store)
    audit.record("simulation.start", outcome="accepted")
    store.close()

    reopened = SCADAStore(database)
    assert CommandAudit(reopened).list_entries()[0]["command"] == "simulation.start"
    reopened.close()



def test_historian_retains_last_known_value_with_bad_quality_when_rtu_is_offline():
    store = SCADAStore()
    grid = PowerGridModel()
    historian = Historian(store)
    snapshot = grid.snapshot()
    target_id = "BUS-MADINAH-33"
    first = next(item["voltage_pu"] for item in snapshot["buses"] if item["id"] == target_id)
    historian.record_snapshot(snapshot)
    snapshot["buses"] = [
        {**item, "voltage_pu": 0.5 if item["id"] == target_id else item["voltage_pu"]}
        for item in snapshot["buses"]
    ]
    historian.record_snapshot(snapshot, quality_by_target={target_id: "BAD"})
    series = historian.get_series(target_id, "voltage_pu")
    assert len(series) == 2
    assert series[-1]["value"] == first
    assert series[-1]["quality"] == "BAD"
    store.close()
