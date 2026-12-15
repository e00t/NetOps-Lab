# Cyber Range Architecture

## Status

This document defines the target architecture and distinguishes it from current capabilities. The current application includes an in-memory network simulator, a deterministic SOC assessment, and a dedicated local Linux runner that executes exact allowlisted commands in a constrained disposable container. The runner is not a full per-attempt cyber range, does not start or reload SSH services, and must not be exposed to multiple untrusted learners.

## Product direction

Evolve NetOps Lab into a modular, isolated cyber range while preserving the existing network-operations simulator.

Training domains:

1. **Network operations** — topology, availability, latency, packet loss, and incident handling.
2. **Red Team** — authorized security assessment against explicitly provisioned lab targets only.
3. **Blue Team / SOC** — telemetry review, alert triage, investigation, containment, and validation.
4. **Incident response** — preparation, detection, analysis, containment, eradication, and recovery.
5. **System recovery** — backup validation, restore, service checks, and post-recovery evidence.

## Target architecture

- **Web client:** mission briefing, terminal/session view, topology, evidence, timeline, scoring, and instructor feedback.
- **API:** identity, mission catalog, attempt lifecycle, authorization, audit events, and scoring.
- **Lab orchestrator:** provisions and destroys per-attempt environments; owns lifecycle and quotas. The current local runner is a single shared container and does not yet provide per-attempt provisioning.
- **Execution adapters:** Docker for disposable service-level labs; KVM/Proxmox for full operating-system labs where required.
- **Telemetry:** Wazuh, Suricata, Zeek, and host logs, introduced only with a documented data contract and resource budget.
- **Evidence store:** per-attempt artifacts with retention limits and no secrets.
- **Evaluator:** validates observable system state and evidence, not button clicks or self-reported completion.

## Execution tiers

| Tier | What it means | Appropriate use |
|---|---|---|
| Guided | Instructions and curated evidence; no target execution | Introductory concepts |
| Container lab | Real processes and services inside disposable, isolated containers | Linux services, logs, network services, configuration |
| VM lab | Full guest operating systems and snapshots | Windows Server, Active Directory, endpoint response, realistic recovery |
| Integrated range | Multiple isolated hosts plus telemetry and orchestration | Multi-stage Red/Blue exercises |

The UI must display the active tier clearly. Guided exercises must never be labelled as live or hands-on execution.

## Current learner progress storage

- Anonymous browser profiles are keyed by a cryptographically random, HttpOnly, SameSite=Strict cookie; only a SHA-256 hash of the token is stored in SQLite.
- Mission attempts, first-completion XP, Linux hardening completion, Purple Team stage results, and post-exercise reports are scoped to that browser profile.
- Docker Compose stores the database in the named `netops-data` volume. Set `NETOPS_COOKIE_SECURE=true` when serving over HTTPS.
- Clearing browser cookies loses access to the anonymous profile. There is no account recovery, email identity, cross-device sync, or multi-tenant operator console.
- The current deployment is intended as a single local instance. Do not horizontally scale API workers or expose it as a public multi-user service without a transactional persistence and identity review.

## First vertical slice

Deliver one complete, verifiable Blue Team exercise before adding offensive tooling:

**Linux service incident — investigate, contain, harden, validate**

- Provision a disposable Linux target with a deliberately documented, non-production configuration.
- Generate bounded, deterministic service and authentication events.
- Give the learner a constrained command interface inside the exercise container. A full interactive shell is not part of the current runner.
- Require review of actual local logs and service state.
- Require a configuration change that improves the target's security without breaking the service.
- Verify the resulting configuration and service health independently.
- Capture a redacted command/evidence timeline.
- Destroy the environment and confirm that the next attempt starts clean.

No public-facing ports, host filesystem mounts, Docker socket mounts, privileged containers, host networking, or access to the host network are allowed for learner workloads.

## Mission contract

Each mission must define:

- Stable ID, version, title, domain, difficulty, prerequisites, and estimated duration.
- Learning objectives and authorized scope.
- Exact lab tier and required resources.
- Provisioning and teardown behavior.
- Starting-state assertions.
- Learner tasks and allowed tools.
- Success criteria expressed as machine-checkable assertions.
- Safety constraints and prohibited actions.
- Evidence captured and retention period.
- Reset behavior and failure handling.

A mission is not ready for release until its evaluator tests both success and failure paths.

## Reliability requirements

- Every attempt has a unique ID and isolated resource namespace.
- Provisioning is idempotent and has a hard timeout.
- Teardown runs on completion, failure, cancellation, and expiry.
- Resource quotas cap CPU, memory, storage, process count, and runtime.
- A failed teardown marks the attempt as requiring operator cleanup; it must not silently report success.
- Scoring is derived from verified state and evidence.
- The baseline is snapshotted and restored between attempts.
- All timestamps are UTC and audit records are append-only.

## Delivery sequence

1. Architecture, threat model, and mission contract.
2. Mission catalog and attempt API, explicitly marked as catalog-only until an executor exists.
3. Isolated container executor and lifecycle tests.
4. First Blue Team vertical slice and independent evaluator.
5. Telemetry integration and incident timeline.
6. VM adapter for Windows/Linux system-level scenarios.
7. Red Team exercises with allowlisted targets, constrained tooling, and strict egress denial.
8. Team exercises, scoring, replay, and instructor controls.

## Definition of done

A feature is complete only when source code, tests, documentation, safety controls, and a successful CI run agree. A screenshot or UI animation is not evidence that a lab operation occurred.
