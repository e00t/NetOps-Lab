# NetOps Lab

> **العربية أولًا | Arabic first**
>
> اقرأ [التوثيق العربي الكامل](README.ar.md) أو تابع [التوثيق الإنجليزي](README.md). واجهة المنصة تبدأ بالعربية، ويمكن تغيير اللغة من المحدد أسفل صورة الواجهة.

---


> **Learn by investigating. Practice by doing.**
>
> **تعلّم بالتحقيق، واكتسب المهارة بالممارسة.**

NetOps Lab is an open learning workspace for network operations and cybersecurity fundamentals. Explore a virtual network, investigate evidence-led missions, understand incident response, and build a structured skills pathway — in English or Arabic.

The goal is simple: make technical learning approachable, practical, and measurable without making language a barrier.

![NetOps Lab cyber operations training workspace](frontend/public/netops-lab-hero.svg)

The dashboard automatically selects matching English or Arabic illustrations when the learner changes the workspace language. The localized SVG artwork is maintained as editable source in `frontend/public/`.

See the full [bilingual project overview](docs/PROJECT_OVERVIEW.md) for the learning philosophy, language-accessibility goals, and current implementation boundaries. See the [terminology and editorial guide](docs/TERMINOLOGY.md) for consistent Arabic and English wording.


## Generated interface concepts

The following original visual concepts illustrate the intended presentation direction. They are design previews, **not live screenshots or telemetry**; the running dashboard below remains interactive and uses the project's actual simulated data.

| Workspace concept | Network operations dashboard concept |
|---|---|
| ![NetOps Lab bilingual workspace design concept](assets/generated/workspace-overview.svg) | ![NetOps Lab network operations dashboard design concept](assets/generated/network-dashboard.svg) |

The frontend also received an additive visual refresh: refined navigation, responsive mobile navigation, updated cards and panels, clearer focus states, and improved contrast. Existing simulator, training, backup, and bilingual behavior is preserved.


## Project visuals

The repository includes a small, self-contained SVG visual system for documentation and project sharing. These diagrams describe the **current implementation boundaries** rather than planned integrations.

![NetOps Lab — Learn by investigating](assets/hero.svg)

| Visual | Purpose |
|---|---|
| [Dark hero](assets/hero.svg) · [Light hero](assets/hero-light.svg) · [Logo](assets/logo.svg) | Project identity and presentation |
| [Current architecture](assets/architecture.svg) | Implemented application components and data boundaries |
| [Learning paths](assets/paths.svg) | Network Operations, Red Team concepts, Blue Team/SOC, and Recovery |
| [Investigation sequence](assets/sequence.svg) | Synthetic flow generation through analyst review |
| [Implementation roadmap](assets/roadmap.svg) | Implemented, partial, and planned work |
| [Social preview artwork](assets/social-preview.svg) | Source artwork for a repository social preview |

A set of reusable SVG symbols is available in [assets/icons](assets/icons/): router, switch, firewall, server, alert, terminal, traffic, shield, network, recovery, and learning.

### Diagram accuracy

- The architecture shows the React dashboard, FastAPI API, in-memory virtual simulator, synthetic traffic and detection modules, and disposable Linux runner.
- The synthetic investigation sequence does not represent live packet capture, external SIEM ingestion, automated blocking, or automated containment.
- The roadmap separates implemented features from partial/documented work and future plans. A roadmap item is not a claim that the feature is already available.

The social preview file is SVG source artwork. GitHub repository social-preview settings may require exporting it to PNG or JPG before upload.


## SCADA / Power Systems Training Lab

The repository includes an isolated SCADA / Power Lab with a fictional five-city power-grid model, AC load flow, training protection and breakers, HMI/SLD, alarms, Historian, command audit, and a read-only logical RTU communications bridge to the NetOps simulator.

- [SCADA / Power Lab — English guide](docs/SCADA_POWER_LAB.md)
- [مختبر SCADA وأنظمة القدرة — الدليل العربي](docs/SCADA_POWER_LAB.ar.md)

The optional protocol gateway demonstrates read-only Modbus TCP, OPC UA measurements, and MQTT telemetry on a private internal Docker network. It currently runs its own training-grid instance and is not yet driven by the NetOps communications bridge. The electrical grid and all measurements are fictional simulation data; this is not a production SCADA system and must never be connected to or used to control real equipment.

## Personal single-user scope

NetOps Lab is designed as a local personal learning workspace. No account, login provider, instructor role, or multi-user setup is required. The optional Keycloak + PostgreSQL files are retained only for possible future experimentation and are not part of normal setup. Use the standard Docker Compose command below. Personal progress can be exported and restored using the in-app backup controls; see [Personal Backup and Restore](docs/PERSONAL_BACKUP.md) or [النسخ الاحتياطي والاستعادة](docs/PERSONAL_BACKUP.ar.md).

## Bilingual hands-on lab library

The `labs/` directory contains guided exercises in Arabic and English. Labs 01–04 document verified simulator endpoints for topology inspection, simulated fault injection, event triage, and safe API automation. Lab 05 now provides safe guided assessments for authorized-scope review and evidence-based finding reports; it does not execute scans or exploits. Lab 06 now includes one bilingual Purple Team validation scenario; see [the Lab 06 guide](labs/06-purple-response/).

- [Browse all labs](labs/README.md)
- Mobile project banners: [English](assets/hero-mobile.svg) · [العربية](assets/hero-mobile-ar.svg)
- Learning-path icons: [Network Operations](assets/icons/path-network-ops.svg) · [Red Team](assets/icons/path-red-team.svg) · [Blue Team](assets/icons/path-blue-team.svg) · [Recovery](assets/icons/path-recovery.svg)

## Explore the learning paths

![Cyber range, red team and blue team training illustration](frontend/public/cyber-range.svg)

![Incident response and recovery workflow](frontend/public/incident-recovery.svg)

- **Network Operations** — inspect topology, device health, links, and controlled faults.
- **Red Team** — learn assessment methodology and authorized lab practices.
- **Blue Team / SOC** — read evidence, triage alerts, investigate incidents, and plan containment.
- **Recovery & Resilience** — understand backup integrity, restoration, and verification.

**One workspace. Two languages. A clear path from concepts to practice.**


> **Safety boundary:** The network topology remains simulated. The Linux practice terminal runs a fixed allowlist of real commands inside a separate disposable container. It does not scan, connect to, or modify real networks or the host system.

## Security and privacy

- No API keys, access tokens, passwords, private IP addresses, or personal data are required or included.
- The simulator uses synthetic device IDs and metrics; the Linux runner uses reserved documentation IP addresses in synthetic logs and does not configure real network endpoints.
- Docker ports are bound to `127.0.0.1` by default so the demo is local to the host.
- Do not add secrets to source files or commit them. Use environment variables for any future integrations.
- No real-device control or external network execution is implemented.

## Lab integrations

NetOps Lab includes an informational integration catalog for three external lab platforms:

- **Containerlab** — container-based network labs and topology lifecycle.
- **GNS3** — graphical network emulation and multi-vendor lab workflows.
- **EVE-NG** — multi-vendor network emulation labs.

Containerlab supports an optional read-only lab inventory connection through its official API server. GNS3 and EVE-NG remain documentation-only. The Containerlab connector does not deploy labs or execute node commands. See [Integration guide](docs/INTEGRATIONS.md) for secure setup.

## Features

- Sample topology of routers, switches, firewalls, and servers.
- Device health, interface, and link status.
- Controlled simulated faults and incident/event history.
- Resettable baseline lab.
- REST API and browser-based dashboard.

## Skill progression

The dashboard, device metadata, skill tree, Mission Center, and Linux practice terminal support Arabic and English. The skill tree combines a local self-reported study tracker with assessment-verified skills from passed SOC, network, Red Team scope-review, and Linux hardening exercises; this is **not** a professional certification. The Mission Center currently includes eight synthetic assessments: SSH incident triage, SOC containment and evidence preservation, DHCP outage investigation, TCP/443 and UDP/53 flow analysis, authorization/scope review, authorized finding validation and reporting, backup integrity validation, and a disaster recovery drill covering RTO, RPO, and service dependencies. The Red Team exercise is a rules-of-engagement decision assessment only; it does not scan or exploit systems. The Linux terminal runs a fixed set of real commands inside a disposable Linux container and supports a controlled SSH configuration hardening exercise.

## Cyber range direction

One bilingual Purple Team validation scenario is available in the workspace through `/api/v1/purple/scenarios`. It correlates a fictional authorized Red Team test with a synthetic Blue Team detection, validates a safe isolated retest (175 XP), then offers a second closeout stage for evidence-preserving containment, recovery verification, and reporting (75 XP). Stage two unlocks only after stage one is passed. A bilingual post-exercise report can be generated from the recorded assessment results, timestamps, evidence references, and recommendations, and exported as JSON. These records are stored in SQLite under an anonymous browser profile and survive API restarts. They are not linked to a registered account or recoverable across devices; clearing the browser cookie removes access to that profile. The report is not live telemetry, a production incident record, or a SIEM export. The exercise does not run attacks, block traffic, or modify production.\n\nThe project is a personal single-user cyber range covering network operations, Red Team assessment methodology, Blue Team/SOC, incident response, and recovery. The current Red Team lab provides two guided assessments for authorized-scope review and evidence-based finding validation/reporting; it does not perform scans or exploits. The Linux command runner is isolated and allowlisted, but **multi-host cyber-range execution, live attack simulation, multi-scenario Purple Team workflows and production SIEM agents are not implemented**. Mission attempts, assessment XP, verified skills, and Purple Team reports are stored in SQLite under an anonymous browser-scoped profile and survive API restarts. The in-app backup exports and restores SQLite profile data together with the browser's self-study marks and language preference; it does not include the session cookie or credentials. Restore replaces the current saved data, so keep a safe copy before restoring. Self-study marks remain local to the browser. Registered accounts and cross-device identity are not part of the personal project scope.

- [Cyber range architecture and delivery plan](docs/CYBER_RANGE_ARCHITECTURE.md)
- [Cyber range security model and release gates](docs/CYBER_RANGE_SECURITY.md)
- [Release readiness and acceptance matrix](docs/RELEASE_READINESS.md) · [جاهزية الإصدار بالعربية](docs/RELEASE_READINESS.ar.md)
- [Cyber range lab workspace status](labs/cyber-range/README.md)

The current Linux command-execution exercise is available locally in a restricted shared runner. Per-user identity and multi-tenant isolation are future options, not requirements for this single-user personal project.

## Quick start (Docker)

```bash
docker compose up --build
```

- Dashboard: http://127.0.0.1:5173
- API: http://127.0.0.1:8000
- API docs: http://127.0.0.1:8000/docs


## First hands-on Linux challenge

1. Start the stack with `docker compose up --build`.
2. Open the dashboard at `http://127.0.0.1:5173` and choose Arabic or English.
3. In **Linux practice terminal**, inspect the evidence:
   `cat /tmp/netops-lab/auth.log`
4. Inspect the SSH configuration:
   `cat /tmp/netops-lab/sshd_config`
5. Apply the approved hardening action:
   `harden-ssh`
6. Select **Verify hardening**. The API independently reads the configuration and runs `sshd -t`; the challenge awards 180 XP only when the required settings are present and valid.
7. Use `reset-lab` to restore the initial vulnerable training configuration.

## أول تحدٍ عملي

1. شغّل المشروع بالأمر `docker compose up --build`.
2. افتح `http://127.0.0.1:5173` واختر العربية أو الإنجليزية.
3. من **طرفية Linux التدريبية** اقرأ سجل الأدلة بالأمر `cat /tmp/netops-lab/auth.log`.
4. افحص إعدادات SSH بالأمر `cat /tmp/netops-lab/sshd_config`.
5. طبّق الإعدادات الآمنة بالأمر `harden-ssh`.
6. اضغط **تحقق من التحصين**. سيفحص النظام الإعدادات بصورة مستقلة، ولن يمنح نقاط الخبرة إلا بعد نجاح التحقق.
7. استخدم `reset-lab` لإعادة المختبر إلى حالته التدريبية الأولية.

## Local development

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -e ".[dev]"
uvicorn netops_lab.main:app --reload
pytest
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The Vite development server proxies API requests to `http://localhost:8000`. The isolated Linux terminal requires the Docker Compose runner service; when running only the backend and frontend manually, the terminal intentionally reports that the runner is unavailable.

## Simulated fault types

- Device unavailable
- Interface down
- Packet loss
- High latency

Faults only change simulator state in memory. They do not generate packets or traffic.

## API

- `GET /health`
- `GET /api/v1/lab/commands`\n- `POST /api/v1/lab/command`
- `POST /api/v1/lab/verify`\n- `GET /api/v1/profile` (anonymous browser profile metadata) and `GET /api/v1/progress` (persistent assessment-backed progress for that browser profile)
- `GET /api/v1/missions`
- `GET /api/v1/missions/{mission_id}`
- `POST /api/v1/missions/{mission_id}/attempts`
- `GET /api/v1/attempts/{attempt_id}`
- `POST /api/v1/attempts/{attempt_id}/submit`
- `GET /api/v1/integrations`
- `GET /api/v1/topology`
- `GET /api/v1/devices`
- `GET /api/v1/devices/{device_id}`
- `GET /api/v1/events`
- `GET /api/v1/incidents`
- `POST /api/v1/faults`
- `POST /api/v1/faults/{fault_id}/resolve`
- `POST /api/v1/lab/reset`

Interactive OpenAPI documentation: `/docs`.

## License

MIT. See [LICENSE](LICENSE).


## Additive plugin foundation and synthetic traffic

The optional add-on registry and synthetic traffic engine are additive modules. The existing network simulator, faults, event log, missions, and Linux lab remain available independently.

The traffic engine is disabled by default. It creates bounded **flow records in application memory** between known simulator assets; it does not create packets, open sockets, run ping, or communicate with real devices or networks.

New endpoints:

- `GET /api/v1/addons` — list core and optional modules.
- `GET /api/v1/traffic/status` — inspect the traffic engine state.
- `POST /api/v1/traffic/generator/start` — enable synthetic flow generation with bounded configuration.
- `POST /api/v1/traffic/generator/stop` — stop generation without affecting the core simulator.
- `POST /api/v1/traffic/flows/generate` — generate one bounded batch of synthetic flow records.
- `GET /api/v1/traffic/flows` — read stored flow records.
- `GET /api/v1/traffic/metrics` — read aggregate metrics.

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/traffic/generator/start \
  -H "Content-Type: application/json" \
  -d '{"seed":42,"flows_per_read":5,"base_latency_ms":8,"jitter_ms":2,"base_packet_loss_percent":0.2,"congestion_factor":0.15}'

curl -X POST http://127.0.0.1:8000/api/v1/traffic/flows/generate
curl http://127.0.0.1:8000/api/v1/traffic/metrics
curl -X POST http://127.0.0.1:8000/api/v1/traffic/generator/stop
```

The generator uses a reproducible random seed, bounded batch sizes, a bounded in-memory history, and an explicit `simulation_only` marker. Starting or stopping it appends an informational event using the existing event structure.


## Detection Engine / Mini SIEM (synthetic data)

The defensive detection add-on analyzes only flow records generated by the in-memory synthetic traffic engine. It does not ingest external telemetry, execute commands, block traffic, or perform automated response.

Initial rules:

- `NET-001` — synthetic TCP flows targeting SSH/22 (medium).
- `NET-002` — latency above 80 ms or packet loss above 2% (high).
- `NET-003` — one source reaching at least three distinct lab assets in one analysis batch (medium).

Endpoints:

- `GET /api/v1/detection/rules` — detection rule catalog.
- `POST /api/v1/detection/analyze` — analyze the latest stored synthetic flows; duplicate rule/flow pairs are deduplicated.
- `GET /api/v1/detection/alerts` — list alerts; optional status filter.
- `POST /api/v1/detection/alerts/{alert_id}/status` — move an alert to acknowledged, investigating, or resolved.
- `GET /api/v1/detection/metrics` — alert counts by status and severity.

Alert state is held in memory and resets when the API process restarts. This is a training Mini SIEM, not a production SIEM or a live security monitoring integration.
