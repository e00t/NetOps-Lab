<div align="center">

# NETOPS LAB

### Learn by investigating. Practice by doing.

**A bilingual cyber operations and network engineering learning workspace — with an isolated SCADA / Power Systems training lab.**

[العربية](README.ar.md) · **English**

![CI](https://github.com/e00t/NetOps-Lab/actions/workflows/ci.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-35b89b.svg)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript-3178C6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

</div>

<p align="center">
  <img src="assets/visuals/netops-lab-hero.svg" alt="NetOps Lab cyber operations workspace illustration" width="100%">
</p>

> **One workspace. Practical labs. Clear learning paths.**
>
> NetOps Lab is a personal, single-user learning environment for exploring network operations, cybersecurity fundamentals, incident investigation, recovery workflows, and power-systems operations concepts. It combines an interactive simulated network with guided exercises and a dedicated SCADA training module.

## Explore the project

| Architecture | Learning journey |
|:--:|:--:|
| ![System architecture](assets/visuals/architecture-map.svg) | ![Learning paths](assets/visuals/learning-journey.svg) |

*These are original repository illustrations explaining the project structure and learning paths. They are not screenshots, live telemetry, or claims of production deployment.*

## What can you do?

### Network operations
- Explore a virtual topology of routers, switches, firewalls, and servers.
- Inspect device health, interfaces, links, and simulated network events.
- Inject controlled faults — device outages, interface failures, packet loss, and latency — then investigate and restore the lab.
- Review topology and simulator state through a REST API and browser dashboard.

### Cybersecurity learning
- Follow guided Red Team scope and assessment-methodology exercises without running scans or exploits.
- Investigate synthetic traffic and defensive detection alerts in the Blue Team / SOC workspace.
- Practice evidence review, incident triage, response decisions, and recovery validation.
- Use the Purple Team validation scenario to connect an authorized test narrative with synthetic defensive evidence.

### SCADA / Power Systems Training Lab
- Explore a fictional five-city electrical training grid inspired by the western region of Saudi Arabia.
- Study AC load flow, buses, generators, transmission lines, transformers, loads, breakers, and protection training logic.
- Use an HMI and single-line diagram (SLD), review alarms, inspect Historian trends, and examine command audit records.
- Explore read-only Modbus TCP, OPC UA, and MQTT protocol demonstrations on a private internal Docker network.
- Observe how simulated NetOps link failures affect the logical communication quality of training RTUs.

### Guided practice and progress
- Work through bilingual missions and a structured skills pathway.
- Use a restricted Linux practice terminal running in a disposable Docker container.
- Export and restore personal progress with the in-app JSON backup tools.
- Use the workspace in Arabic or English; Arabic is the default for a new visitor.

## Start in a few minutes

**Requirements:** Docker Engine and the Docker Compose plugin.

```bash
git clone https://github.com/e00t/NetOps-Lab.git
cd NetOps-Lab
docker compose up --build
```

Open the local workspace:

| Service | Address |
|---|---|
| Dashboard | http://127.0.0.1:5173 |
| API | http://127.0.0.1:8000 |
| Interactive API docs | http://127.0.0.1:8000/docs |

To stop the lab:

```bash
docker compose down
```

## Technology

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Network simulation | In-memory virtual topology and fault simulator |
| Power systems | pandapower AC load-flow training model |
| Industrial protocols | Modbus TCP, OPC UA, MQTT demonstrations |
| Persistence | SQLite for supported local records and progress |
| Isolation | Docker Compose services and private internal SCADA network |
| Quality | pytest, Ruff, frontend checks/build, Docker Compose E2E |

## Project map

```text
NetOps-Lab/
├── backend/                 # FastAPI application and simulation modules
├── frontend/                # React + TypeScript workspace
├── labs/                    # Guided Arabic and English exercises
├── docs/                    # Architecture, security, setup and SCADA guides
├── scada/                   # Supporting SCADA service configuration
├── assets/visuals/          # Original repository showcase illustrations
└── docker-compose.yml       # Local multi-service environment
```

Useful documentation:
- [SCADA / Power Lab — English](docs/SCADA_POWER_LAB.md) · [العربية](docs/SCADA_POWER_LAB.ar.md)
- [Browse the lab library](labs/README.md)
- [Architecture and project overview](docs/PROJECT_OVERVIEW.md)
- [Security model and isolation](docs/CYBER_RANGE_SECURITY.md)
- [Integrations guide](docs/INTEGRATIONS.md)
- [Personal backup and restore](docs/PERSONAL_BACKUP.md)

## Language support

The workspace supports Arabic and English, including right-to-left and left-to-right layouts. New visitors start in Arabic; the language selector is available in the workspace header. The repository documentation is also available in both languages:

- **English:** this page.
- **العربية:** [اقرأ صفحة المشروع باللغة العربية](README.ar.md).

## Safety, scope and honest limitations

NetOps Lab is a **training simulator**, not a production network-management platform, commercial SOC, or certified industrial control system.

- Network devices, traffic, incidents, and electrical-grid values are simulated.
- The power grid is fictional and does not represent the real Saudi electricity network or any operator's assets.
- The SCADA protocol gateway is a demonstration service on an isolated internal Docker network. It uses its own training-grid instance; it is not a production control gateway.
- The Linux practice terminal exposes a fixed allowlist of commands inside a disposable container.
- Red Team learning activities focus on scope, methodology, and evidence-led assessment; they do not perform real-world scanning or exploitation.
- Do not connect this project to production networks, real substations, operational technology, or physical equipment.

Read the [SCADA safety notes](docs/SCADA_POWER_LAB.md) and [Cyber Range security model](docs/CYBER_RANGE_SECURITY.md) before experimenting.

## Personal project by design

This repository is designed as a local personal workspace. It does not require user registration, a login provider, instructor accounts, or multi-user administration. Keep the lab local and back up your progress before restoring a backup.

## Contributing

Issues, bug reports, documentation improvements, and carefully scoped pull requests are welcome. Preserve the project's simulation-only boundary, isolation assumptions, bilingual experience, and backward compatibility.

## License

Released under the [MIT License](LICENSE).
