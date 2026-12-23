# SCADA / Power Systems Training Lab

> **Simulation only.** This module is an educational power-system model. It is not connected to the Saudi electricity grid, a utility, a real substation, field RTUs, or production SCADA. Never use it to operate real equipment.

## What is included

The SCADA Power Lab is an additive module in NetOps Lab. It adds a fictional five-city Western Region training grid (Yanbu, Rabigh, Jeddah, Makkah, and Madinah) without replacing the existing network simulator, missions, cyber range, or backup features.

The electrical model contains:

- 15 buses across 380 kV, 110 kV, and 33 kV levels.
- 3 generator units, 10 transmission/sub-transmission lines, 10 transformers, and 5 representative city loads.
- A pandapower AC Newton–Raphson load-flow calculation.
- Bus voltage magnitude/angle, line and transformer loading/current, active/reactive power, and calculated losses.
- Breaker operations, protection checks, training fault scenarios, alarms, historical samples, and operator command audit.

The five-city topology and all electrical parameters are fictional representative training data. They do not describe actual substations, line routes, ratings, or operating limits.

## HMI / control-centre interface

Open the NetOps Lab dashboard after startup and select the SCADA / Power Lab workspace. The interface includes:

- A single-line training diagram (SLD) with selectable buses and equipment.
- City and equipment measurements from the SCADA API.
- Breaker open/close actions; close operations are checked against the training protection interlocks.
- Alarm list, acknowledgement, and state filters.
- Historian trend view and operator command audit.
- Training load-factor adjustment followed by a new load-flow solve.
- RTU communications status derived from the NetOps simulator.

The SLD is a training schematic, not an operational switching diagram. The nominal 60 Hz display is a fixed model value; the model does not calculate dynamic frequency response or transient stability.

## Protection and simulation limits

The training protection logic includes undervoltage (27), overvoltage (59), and time-overcurrent-style loading (51) checks. It can issue simulated breaker trips and record alarm transitions.

This is not a utility-grade protection relay model. It does not provide electromagnetic transient simulation, short-circuit waveform analysis, validated relay coordination, differential protection studies, arc-flash analysis, thermal models, or certified protection settings. Do not use its values to size, commission, or protect electrical equipment.

## NetOps communications bridge

The FastAPI SCADA runtime reads the existing NetOps simulator snapshot through a read-only bridge. Five illustrative RTU paths are mapped to selected simulated NetOps links.

- Link availability, packet loss, and latency determine RTU communication state and data quality.
- Communication degradation updates the HMI, communication alarms, and Historian quality metadata.
- A lost communications path does **not** change the electrical grid model, load-flow values, breakers, or power equipment state.
- Restoring the simulated link restores RTU communications and clears the corresponding communication alarms.

This is a logical training integration. It does not represent a real telecom design or utility RTU network.

## Industrial protocol gateway

The optional `scada-protocols` Docker service exposes a separate, isolated training-grid process:

| Interface | Internal endpoint | Behavior |
|---|---|---|
| Modbus TCP | `scada-protocols:5020` | Function 03 (Read Holding Registers) only; writes and unsupported functions are rejected. |
| OPC UA | `opc.tcp://scada-protocols:14840/scada/` | Training-grid measurement nodes are exposed as read-only variables. |
| MQTT | `mqtt-broker:1883` | JSON telemetry is published to `netops-lab/scada/telemetry`. |

**Important separation:** this protocol gateway owns its own PowerGridModel instance. It is not currently fed by the FastAPI SCADA runtime or by the NetOps communications bridge. Consequently, a fault in the NetOps simulator changes the RTU communication state shown by the HMI/API/Historian, but it does not currently alter the separate gateway's Modbus, OPC UA, or MQTT telemetry. Do not interpret the protocol gateway as a complete end-to-end utility SCADA deployment.

The gateway and MQTT broker are attached only to the Docker `scada-net` network, configured as internal. Their ports are not published to the host. The current training configuration uses OPC UA NoSecurity with anonymous access and an MQTT listener that permits anonymous clients. These settings are acceptable only within this isolated local training network; do not expose the services, publish their ports, or reuse this configuration in a production environment.

## API reference

All routes are prefixed with `/api/v1/scada`. OpenAPI documentation is available at `http://127.0.0.1:8000/docs` after startup.

| Method | Path | Purpose |
|---|---|---|
| GET | `/snapshot` | Solved grid, equipment, alarms, and communication snapshot. |
| GET | `/communications` | Read-only RTU communication state and data quality. |
| GET | `/breakers` | List training breakers. |
| POST | `/breakers/{breaker_id}/open` | Open a training breaker. |
| POST | `/breakers/{breaker_id}/close` | Close a breaker after protection interlock checks. |
| GET | `/alarms` | List/filter alarms. |
| POST | `/alarms/{alarm_id}/acknowledge` | Acknowledge an alarm. |
| GET | `/historian/series` | Read a measurement history series. |
| GET | `/audit` | Read operator command audit entries. |
| POST | `/loads/{load_id}/factor` | Change a training load factor and solve again. |

The API is intended for the local personal training workspace. It is not an authenticated or production control API. Keep the application bound to localhost as configured by the standard Compose file.

## Run locally

From the repository root:

```bash
docker compose up --build
```

Then open:

- Dashboard: `http://127.0.0.1:5173`
- API / OpenAPI: `http://127.0.0.1:8000/docs`

To stop the stack:

```bash
docker compose down
```

The SCADA Historian, alarms, and audit store defaults to `:memory:` unless `SCADA_DB_PATH` is explicitly configured for the API process. With the default configuration, these records are process-local and are not durable across API restarts. NetOps application data uses its separately configured Docker volume.

## Validation

The repository CI workflow validates backend tests and linting, frontend localization/build, the isolated runner, and Docker Compose smoke tests. The SCADA checks cover the electrical model, protection/operations, API behavior, NetOps communication bridge, Modbus reads/rejections, OPC UA read-only behavior, MQTT telemetry, and Docker network isolation.

Passing CI demonstrates the tested software behavior in the training environment; it is not a safety certification, utility acceptance test, or proof of suitability for operational deployment.
