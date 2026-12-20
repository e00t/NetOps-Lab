# Release Readiness and Acceptance Matrix

**Product scope:** single-user personal learning workspace, intended to run locally.
**Status:** engineering checklist; not a production security certification.

NetOps Lab is not currently intended to be a hosted multi-user service. Registered accounts, external identity providers, instructor/admin roles, learner rosters, cross-device account sync, and per-learner isolation are **out of scope** for the personal release. The optional Keycloak overlay is retained only as a future experiment; it is not required to build or run the application and is not connected to application authentication.

## Implemented and covered by repository CI

| Area | Current state | Evidence / boundary |
|---|---|---|
| Network simulator | Implemented | Virtual topology, device state, simulated faults, events, incidents, and reset |
| Mission Center | Implemented | Eight deterministic assessments with attempt and progress persistence |
| Skill Tree | Implemented | Four learning tracks; self-study marks are distinct from assessment-verified skills |
| Linux practice | Implemented with limits | Fixed command allowlist in one hardened local runner; shared runner is acceptable for the single-user scope |
| Synthetic traffic | Implemented | In-memory flow records only; no packets or external network connections |
| Detection engine | Implemented | Deterministic rules over synthetic flows; not a production SIEM |
| Purple Team | Partial but usable | One two-stage validation scenario; more scenarios are an enhancement |
| Red Team guided lab | Available | Two existing assessments for authorized scope and evidence-based reporting; no scanning or exploitation |
| Personal backup | Implemented | In-app JSON export/restore covers SQLite profile state, self-study marks, and language preference; restore replaces current saved state |
| Arabic / English UI | Implemented in first-party modules | Arabic-first language choice and RTL/LTR direction; still requires human visual proofreading |
| CI | Verified on previously recorded runs | Backend lint/tests, frontend build, runner tests, hardened-container smoke test, and Docker Compose smoke test; check latest run before release |

## Remaining work for the personal release

1. **Bilingual quality pass:** proofread every visible Arabic and English string, unify technical terminology, and check RTL/LTR layouts on mobile and desktop.
2. **Linux lab reliability:** test start, command allowlist, verification, reset, unavailable-runner handling, and persistence/restart behavior on a clean machine.
3. **Learning coverage:** use the [skill-to-assessment map](SKILL_COVERAGE.md) to verify that each skill's awarded status remains accurate; add a dedicated assessment only when it measures a distinct outcome.
4. **UX and accessibility:** global keyboard focus indicators and reduced-motion support are implemented, and RTL sidebar spacing now follows the responsive breakpoints for medium and narrow screens. Still verify keyboard navigation, language selector placement, responsive layouts, empty/loading/error/success states, and readable charts on mobile and desktop.
5. **Documentation and clean setup:** ensure a fresh clone can be started using the documented commands, with no account setup, provider credentials, or optional identity profile required.
6. **Final regression:** run backend tests, Ruff, frontend translation check, TypeScript build, runner tests, and Docker Compose end-to-end smoke test; record the exact successful commit and run.

## Explicitly deferred (not release blockers)

- Registered accounts, Keycloak/OIDC login, account recovery, and role-based multi-user access.
- Instructor/admin dashboards, learner rosters, and cross-device account synchronization.
- Per-learner/per-attempt runner orchestration and multi-tenant isolation.
- Hosted production deployment, public hostname, TLS operations, and external security certification.
- Live packet capture, external SIEM ingestion, automated blocking/containment, and real network control.

The optional files `compose.identity.yml` and `identity/` are future-development material only. Do not start them for normal personal use. The normal command remains:

```bash
docker compose up --build
```

## Acceptance rule

A feature is complete only when its implementation exists and relevant tests exercise it. Documentation of a design is not implementation. A green CI run does not replace visual review on the target device. Personal-use readiness does not imply production or multi-user security approval.
