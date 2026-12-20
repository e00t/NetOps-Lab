# NetOps Lab · Hands-on Labs

Bilingual, guided exercises for the **currently implemented** network simulator, synthetic traffic and detection modules, missions, and disposable Linux practice runner.

> **Important:** All API examples use the versioned prefix `/api/v1`. Check the live OpenAPI page at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) before adapting an exercise. Commands below operate on the local training stack.

## Labs

| # | Lab | Level | Status |
|---|---|---|---|
| 01 | [Topology Basics](01-topology-basics/) | Beginner | Available |
| 02 | [Fault Injection](02-fault-injection/) | Beginner | Available |
| 03 | [Event Triage](03-event-triage/) | Intermediate | Available |
| 04 | [API Automation](04-api-automation/) | Intermediate | Available |
| 05 | [Red Team Scope and Evidence Review](05-attack-playbook/) | Intermediate–Advanced | Available — guided assessments, no scanning |
| 06 | [Purple Response](06-purple-response/) | Advanced | Available — one bilingual validation scenario |

Each lab has an `ar/README.md` (Arabic explanation, English commands) and an `en/README.md` (English).

## Prerequisites

- Start the project from the repository root: `docker compose up --build`.
- API base URL: `http://127.0.0.1:8000`.
- Optional: install `jq` to format and filter JSON.
- Use the seeded device IDs shown by `GET /api/v1/devices`.

## Reset

The supported reset endpoint is:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/lab/reset
```

This resets the in-memory simulator topology and state. It does not reset every independent add-on's in-memory history.

## Safety and implementation status

- Fault injection changes simulator state only; it does not send packets.
- Traffic and detection exercises use synthetic in-memory records only.
- The Linux practice terminal is a separate disposable container with a fixed command allowlist.
- Lab 05 uses the existing scope-review and finding-validation assessments; it does not provide an attack-playbook engine or perform scanning.
- Lab 06 has one implemented bilingual Purple Team validation scenario at `/api/v1/purple/scenarios`. It correlates synthetic Red Team evidence with the `NET-001` detection rule and awards in-memory XP on first pass. It does not run attacks, block traffic, or change production systems.
