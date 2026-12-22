from netops_lab.scada.netops_bridge import NetOpsSCADABridge


def _links():
    return [
        {"id": "lnk-core-dist", "status": "up", "latency_ms": 1.4, "packet_loss_percent": 0.0},
        {"id": "lnk-core-fw", "status": "up", "latency_ms": 2.1, "packet_loss_percent": 0.0},
        {"id": "lnk-dist-app", "status": "up", "latency_ms": 0.8, "packet_loss_percent": 0.0},
        {"id": "lnk-dist-dns", "status": "up", "latency_ms": 0.9, "packet_loss_percent": 0.0},
    ]


def test_netops_links_up_provide_good_rtu_communications():
    bridge = NetOpsSCADABridge()
    result = bridge.snapshot({"links": _links()})
    assert result["gateway_status"] == "connected"
    assert result["connected_rtus"] == result["total_rtus"] == 5
    assert all(item["quality"] == "GOOD" for item in result["endpoints"])


def test_link_down_marks_communications_stale_without_touching_power_grid():
    bridge = NetOpsSCADABridge()
    healthy = bridge.snapshot({"links": _links()})
    last_good = healthy["endpoints"][0]["last_good_at"]

    links = _links()
    links[0]["status"] = "down"
    disconnected = bridge.snapshot({"links": links})
    yanbu = next(item for item in disconnected["endpoints"] if item["rtu_id"] == "RTU-YANBU")
    rabigh = next(item for item in disconnected["endpoints"] if item["rtu_id"] == "RTU-RABIGH")
    assert yanbu["status"] == "disconnected"
    assert yanbu["quality"] == "BAD"
    assert yanbu["last_good_at"] == last_good
    assert rabigh["status"] == "disconnected"
    assert disconnected["gateway_status"] == "degraded"


def test_link_recovery_restores_good_quality_and_refreshes_last_good_time():
    bridge = NetOpsSCADABridge()
    links = _links()
    bridge.snapshot({"links": links})
    links[0]["status"] = "down"
    bridge.snapshot({"links": links})
    links[0]["status"] = "up"
    recovered = bridge.snapshot({"links": links})
    assert recovered["connected_rtus"] == 5
    assert all(item["quality"] == "GOOD" for item in recovered["endpoints"])


def test_missing_or_unknown_links_fail_safe_as_disconnected():
    bridge = NetOpsSCADABridge()
    result = bridge.snapshot({"links": [{"id": "unrelated", "status": "up"}]})
    assert result["source_available"] is True
    assert result["connected_rtus"] == 0
    assert all(item["reason"] == "unknown_or_missing_link" for item in result["endpoints"])


def test_packet_loss_and_latency_degrade_communication_quality():
    bridge = NetOpsSCADABridge()
    links = _links()
    links[0]["packet_loss_percent"] = 10
    result = bridge.snapshot({"links": links})
    yanbu = next(item for item in result["endpoints"] if item["rtu_id"] == "RTU-YANBU")
    assert yanbu["status"] == "degraded"
    assert yanbu["quality"] == "UNCERTAIN"

    links[0]["packet_loss_percent"] = 75
    critical = bridge.snapshot({"links": links})
    yanbu = next(item for item in critical["endpoints"] if item["rtu_id"] == "RTU-YANBU")
    assert yanbu["quality"] == "BAD"


def test_communication_alarms_are_stable_and_clear_after_recovery():
    bridge = NetOpsSCADABridge()
    links = _links()
    links[0]["status"] = "down"
    first = bridge.snapshot({"links": links})
    repeated = bridge.snapshot({"links": links})
    assert first["alarms"] == repeated["alarms"]
    assert len(first["alarms"]) == 4
    links[0]["status"] = "up"
    recovered = bridge.snapshot({"links": links})
    assert recovered["alarms"] == []
    assert recovered["gateway_status"] == "connected"


def test_bridge_fails_safe_when_netops_snapshot_is_unavailable():
    bridge = NetOpsSCADABridge()
    result = bridge.snapshot(None)
    assert result["source_available"] is False
    assert result["connected_rtus"] == 0
    assert result["gateway_status"] == "disconnected"
    assert all(item["quality"] == "BAD" for item in result["endpoints"])


def test_latency_and_packet_loss_threshold_boundaries_are_deterministic():
    bridge = NetOpsSCADABridge()
    links = _links()
    links[0]["packet_loss_percent"] = 5.0
    result = bridge.snapshot({"links": links})
    yanbu = next(item for item in result["endpoints"] if item["rtu_id"] == "RTU-YANBU")
    assert (yanbu["status"], yanbu["quality"]) == ("degraded", "UNCERTAIN")

    links[0]["packet_loss_percent"] = 0.0
    links[0]["latency_ms"] = 250.0
    result = bridge.snapshot({"links": links})
    yanbu = next(item for item in result["endpoints"] if item["rtu_id"] == "RTU-YANBU")
    assert (yanbu["status"], yanbu["quality"]) == ("degraded", "UNCERTAIN")

    links[0]["latency_ms"] = 2000.0
    result = bridge.snapshot({"links": links})
    yanbu = next(item for item in result["endpoints"] if item["rtu_id"] == "RTU-YANBU")
    assert (yanbu["status"], yanbu["quality"]) == ("degraded", "BAD")
