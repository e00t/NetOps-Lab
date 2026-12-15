# Release Readiness and Acceptance Matrix

**Status:** Engineering acceptance checklist; not a production approval.

This document separates working features from remaining release blockers. A passing CI build is necessary but does not establish production readiness, security certification, or complete bilingual proofreading.

## Implemented and covered by repository CI

| Area | Current state | Evidence / boundary |
|---|---|---|
| Network simulator | Implemented | Virtual topology, device state, simulated faults, events, incidents, and reset |
| Mission Center | Implemented | Eight deterministic assessments with attempt and progress persistence |
| Skill Tree | Implemented | Four learning tracks; self-study marks are distinct from assessment-verified skills |
| Linux practice | Implemented with limits | Fixed command allowlist in one hardened shared local runner; not per-learner isolation |
| Synthetic traffic | Implemented | In-memory flow records only; no packets or external network connections |
| Detection engine | Implemented | Deterministic rules over synthetic flows; not a production SIEM |
| Purple Team | Partial but usable | One two-stage validation scenario; not a multi-scenario orchestration platform |
| Arabic / English UI | Implemented in first-party modules | Arabic-first language choice and RTL/LTR direction; still requires human visual proofreading |
| CI | Passing at the last verified commits | Backend lint/tests, frontend build, runner tests, hardened-container smoke test, and Docker Compose smoke test |

## Release blockers for a production multi-user service

1. **Registered identity:** a development-only self-hosted Keycloak + PostgreSQL overlay, PKCE realm/client import, and private API-to-Keycloak network path have been added. Still to implement: application OIDC login/logout, server-side JWT/JWKS validation, secure session lifecycle, roles and endpoint authorization, account recovery policy, and consent-based anonymous-progress migration. The app does not yet authenticate users.
2. **Per-attempt isolation:** replace the shared runner model with a controller that provisions a separate environment for each learner attempt. Prove filesystem, process, network, and evidence separation under concurrent use.
3. **Authorization:** enforce learner ownership on every attempt, command, verification, reset, report, and instructor operation.
4. **Instructor workspace:** implement and test instructor/admin roles, learner rosters, progress review, scenario assignment, and audit history. No such dashboard should be represented as available until implemented.
5. **Persistence operations:** define retention and deletion, backup schedules, restore drills, concurrency strategy, and operational monitoring.
6. **Security review:** threat model, dependency and image review, secrets/configuration review, rate limits, abuse controls, incident runbook, and external security testing appropriate to deployment.
7. **Bilingual acceptance:** human proofreading of every visible string, plus RTL/LTR visual checks on desktop and mobile for all states.
8. **End-to-end release validation:** test the deployed environment, not only local CI; verify migrations, restart behavior, recovery, performance, accessibility, and rollback.

## Deployment configuration required

**Identity provider decision:** use self-hosted Keycloak backed by PostgreSQL. This avoids depending on a third-party identity provider, but it still requires a persistent server or VM, a stable HTTPS hostname, TLS, backups, and secure bootstrap/admin credentials supplied through deployment secrets. The current repository does not yet contain a wired Keycloak deployment or application login flow. Do not treat this decision as a completed authentication feature.

The deployment owner must supply the public hostname, TLS termination, secure initial administrator credentials, and the final redirect/origin configuration. Secrets must never be committed to the repository.

Production per-attempt environments require an isolated execution platform (for example, a separately managed Kubernetes cluster with restricted namespaces and a narrowly scoped provisioning service). The current shared Docker Compose runner is not a multi-tenant isolation solution. The application must not be given unrestricted Docker socket access as a shortcut.

## Acceptance rule

A row may be marked complete only when the implementation exists, tests exercise the required behavior, and the deployment configuration has been verified. Documentation of a design is not implementation. A green CI run is not a substitute for a production deployment review.
