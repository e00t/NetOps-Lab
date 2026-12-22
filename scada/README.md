# SCADA protocol lab

This protocol stack is an isolated, read-only training integration. It is not
connected to a utility network, field RTUs, PLCs, or production infrastructure.

## Local endpoints

The Compose file publishes test endpoints on loopback only:

- Modbus TCP: `127.0.0.1:15020` (container port 5020)
- OPC UA: `opc.tcp://127.0.0.1:14840/scada/`
- MQTT broker: `127.0.0.1:11883` (container port 1883)
- MQTT telemetry topic: `netops-lab/scada/telemetry`

The protocol gateway and MQTT broker are attached only to the internal Docker
network `scada-net`. They are not attached to the API, web, or cyber-range
networks. The host port bindings use `127.0.0.1`, not a public interface.

## Modbus TCP holding-register map

Only function code 03 (Read Holding Registers) is implemented. Write requests
are rejected with Modbus exception code 01. Register values are unsigned
16-bit integers:

| Address range | Measurement | Encoding |
| --- | --- | --- |
| 0–14 | Bus voltage, in snapshot bus order | p.u. × 10,000 |
| 15–24 | Transmission-line loading, in snapshot line order | percent × 10 |
| 25–34 | Transformer loading, in snapshot transformer order | percent × 10 |

The voltage scale preserves 0.0001 p.u. resolution; loading preserves 0.1%
resolution. The order is stable and follows the arrays returned by the grid
snapshot. Reads outside the mapped range are rejected.

## OPC UA address space

The namespace URI is `urn:netops-lab:scada:training`. Under
`Objects/TrainingGrid`, the gateway exposes `SimulationOnly`,
`NominalFrequencyHz`, and the `buses`, `lines`, `transformers`,
`generators`, and `loads` folders. Equipment folders contain read-only
numeric measurement variables and an `InService` state. Values are refreshed
from the gateway's solved training-grid snapshot.

## MQTT telemetry

The gateway publishes a JSON snapshot approximately once per second with
QoS 0 and retain disabled. Payloads include the simulation marker, solver
status, cities, buses, lines, transformers, generators, and loads.

The broker permits anonymous access only inside the isolated training network.
The host binding is loopback-only for local testing. Do not expose this broker
or reuse this configuration for a production or untrusted network.

## Start and stop

From the repository root:

```bash
docker compose up -d --build scada-protocols mqtt-broker
docker compose logs -f scada-protocols mqtt-broker
docker compose down
```

This training stack is read-only at the protocol boundary. Control commands,
interlocks, API integration, and integration with NetOps link state are
deliberately handled in later SCADA development stages.
