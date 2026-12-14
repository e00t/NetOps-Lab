from netops_lab.models import DeviceStatus, FaultRequest
from netops_lab.simulator import LabSimulator


def test_initial_topology_has_five_devices_and_four_links():
    state = LabSimulator().snapshot()
    assert len(state["devices"]) == 5
    assert len(state["links"]) == 4


def test_device_down_marks_device_and_connected_links_down():
    lab = LabSimulator()
    lab.inject(FaultRequest(target_id="srv-app", fault_type="device_down"))
    assert lab.devices["srv-app"].status == DeviceStatus.OFFLINE
    assert lab.links["lnk-dist-app"].status == "down"


def test_interface_fault_degrades_device():
    lab = LabSimulator()
    lab.inject(FaultRequest(target_id="sw-dist", fault_type="interface_down", interface_id="gi1"))
    assert lab.devices["sw-dist"].status == DeviceStatus.DEGRADED


def test_invalid_target_is_rejected():
    lab = LabSimulator()
    try:
        lab.inject(FaultRequest(target_id="not-a-device", fault_type="device_down"))
    except ValueError as exc:
        assert "does not exist" in str(exc)
    else:
        raise AssertionError("Expected ValueError")


def test_reset_restores_baseline():
    lab = LabSimulator()
    lab.inject(FaultRequest(target_id="sw-dist", fault_type="interface_down", interface_id="gi1"))
    lab.reset()
    assert lab.devices["sw-dist"].status == DeviceStatus.ONLINE
    assert not lab.faults
