"""Isolated SCADA protocol gateway: Modbus TCP, OPC UA, and MQTT telemetry.

This process owns its own training-grid instance. It is deliberately not an
HTTP API and is attached only to the internal Docker SCADA network.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
from contextlib import suppress
from typing import Any

import paho.mqtt.client as mqtt
from asyncua import Server

from netops_lab.scada.grid import PowerGridModel
from .modbus import ModbusRegisterBank, handle_client

LOG = logging.getLogger("netops_lab.scada.protocols")


def measurement_registers(snapshot: dict[str, Any]) -> list[float]:
    """Return a stable, documented ordering of snapshot measurements."""
    values: list[float] = []
    values.extend(float(item["voltage_pu"]) for item in snapshot["buses"])
    values.extend(float(item["loading_percent"]) for item in snapshot["lines"])
    values.extend(float(item["loading_percent"]) for item in snapshot["transformers"])
    return values


async def run_opcua(snapshot_state: dict[str, Any], stop: asyncio.Event) -> None:
    """Expose read-only grid measurements as OPC UA variables."""
    server = Server()
    await server.init()
    server.set_endpoint(os.getenv("SCADA_OPCUA_ENDPOINT", "opc.tcp://0.0.0.0:4840/scada/"))
    namespace = await server.register_namespace("urn:netops-lab:scada:training")
    objects = server.nodes.objects
    grid_node = await objects.add_object(namespace, "TrainingGrid")
    await grid_node.add_variable(namespace, "SimulationOnly", True)
    await grid_node.add_variable(namespace, "NominalFrequencyHz", 60.0)
    for collection in ("buses", "lines", "transformers", "generators", "loads"):
        group = await grid_node.add_object(namespace, collection)
        for item in snapshot_state.get(collection, []):
            node = await group.add_object(namespace, str(item["id"]))
            for key, value in item.items():
                if key == "id" or isinstance(value, bool) or not isinstance(value, (int, float)):
                    continue
                variable = await node.add_variable(namespace, key, float(value))
                await variable.set_writable(False)
            state = await node.add_variable(namespace, "InService", bool(item.get("in_service", True)))
            await state.set_writable(False)
    async with server:
        await stop.wait()


async def main() -> None:
    logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
    grid = PowerGridModel()
    bank = ModbusRegisterBank()
    stop = asyncio.Event()
    host = os.getenv("SCADA_MODBUS_HOST", "0.0.0.0")
    port = int(os.getenv("SCADA_MODBUS_PORT", "5020"))
    mqtt_host = os.getenv("SCADA_MQTT_HOST", "mqtt-broker")
    mqtt_port = int(os.getenv("SCADA_MQTT_PORT", "1883"))
    topic = os.getenv("SCADA_MQTT_TOPIC", "netops-lab/scada/telemetry")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="netops-lab-scada-gateway")
    client.reconnect_delay_set(min_delay=1, max_delay=15)
    client.connect_async(mqtt_host, mqtt_port, keepalive=30)
    client.loop_start()

    snapshot = grid.snapshot()
    bank.update(measurement_registers(snapshot))
    modbus_server = await asyncio.start_server(
        lambda reader, writer: handle_client(reader, writer, bank), host, port
    )
    opcua_task = asyncio.create_task(run_opcua(snapshot, stop))

    async def publish_loop() -> None:
        nonlocal snapshot
        while not stop.is_set():
            snapshot = grid.snapshot()
            bank.update(measurement_registers(snapshot))
            payload = {
                "simulation_only": True,
                "topology_profile": snapshot["topology_profile"],
                "solver": snapshot["solver"],
                "cities": snapshot["cities"],
                "buses": snapshot["buses"],
                "lines": snapshot["lines"],
                "transformers": snapshot["transformers"],
                "generators": snapshot["generators"],
                "loads": snapshot["loads"],
            }
            info = client.publish(topic, json.dumps(payload, separators=(",", ":")), qos=0, retain=False)
            if info.rc != mqtt.MQTT_ERR_SUCCESS:
                LOG.debug("MQTT publish queued with result code %s", info.rc)
            await asyncio.sleep(1)

    publisher = asyncio.create_task(publish_loop())
    LOG.info("SCADA protocol gateway ready: Modbus TCP %s:%s, OPC UA :4840, MQTT %s:%s", host, port, mqtt_host, mqtt_port)
    try:
        async with modbus_server:
            await asyncio.gather(publisher, opcua_task)
    finally:
        stop.set()
        publisher.cancel()
        opcua_task.cancel()
        with suppress(asyncio.CancelledError):
            await publisher
        with suppress(asyncio.CancelledError):
            await opcua_task
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
