# Identity and Lab Isolation Design

**Status:** Proposed architecture; implementation not yet enabled

## Current verified boundary

- Progress is stored in SQLite under an anonymous browser-scoped profile.
- The Linux runner is one shared disposable container with an exact command allowlist, an unprivileged user, read-only root filesystem, bounded temporary storage, dropped capabilities, no-new-privileges, and resource limits.
- The runner has no published host port and uses an internal Docker network.
- The runner workspace and process namespace are shared across API requests. It is not isolated per browser, learner, or attempt.
- Anonymous browser profiles are not registered identities and cannot be recovered across devices.

## Required target architecture

### 1. Trusted identity

Integrate a maintained OpenID Connect provider using Authorization Code Flow with PKCE. Do not implement password storage, password reset, MFA, or credential verification in this application.

Required controls:
- Validate issuer, audience, signature, expiry, nonce, state, and PKCE.
- Use the stable issuer-and-subject pair as the identity key; never use email as the primary key.
- Keep provider secrets server-side and inject them through deployment secrets.
- Use secure, HttpOnly, SameSite cookies and protect state-changing endpoints against CSRF.
- Define logout and session revocation behavior.
- Separate local development identity configuration from production.
- Never silently merge anonymous browser progress into an account. Require explicit confirmation, conflict handling, and an audit record.

Provider selection remains open until the deployment preference is decided: self-hosted identity or managed identity service.

### 2. Per-attempt disposable Linux environments

The API must not receive or mount the Docker socket. A narrowly scoped lab controller should own environment lifecycle operations behind a private authenticated service boundary.

For each attempt:
1. Generate a cryptographically random environment ID.
2. Bind it to the authenticated learner and attempt in persistent metadata.
3. Start a fresh container from a pinned, reviewed image digest.
4. Apply CPU, memory, PID, storage, and wall-clock quotas.
5. Use a dedicated network with internet egress disabled by default.
6. Do not mount host paths, credentials, Docker sockets, or application data.
7. Run as non-root with a read-only root filesystem, dropped capabilities, and no-new-privileges.
8. Route commands only to the environment assigned to the current learner and attempt. Never accept an arbitrary container ID or URL from the browser.
9. Capture bounded, sanitized evidence and command results.
10. Destroy the environment after completion, timeout, cancellation, or failure; cleanup must be idempotent and safely retried.

A shared container with per-user folders is not an acceptable substitute for per-attempt container isolation.

### 3. Authorization and evidence

- Derive learner and attempt identity from the validated server session, not request-body fields.
- Verify ownership on every read, command, verify, reset, and report endpoint.
- Use deny-by-default authorization for instructor and administrator operations.
- Keep learner evidence separate by attempt.
- Record who initiated, reviewed, or closed an attempt, with timestamps and outcome.
- Do not expose environment IDs, internal addresses, host paths, or controller credentials to learners.

### 4. Lifecycle and abuse controls

- Enforce per-learner concurrency limits and global capacity limits.
- Enforce maximum attempt duration and idle timeout.
- Rate-limit environment creation and command execution.
- Bound request and response sizes.
- Ensure cleanup runs after API and controller restarts.
- Reconcile orphaned environments against persistent attempt records.
- Emit structured operational logs without secrets or raw session tokens.

### 5. Persistence and recovery

- Define SQLite backup and restore procedures for the current single-instance deployment.
- Test restoration into a clean environment and verify profile and attempt consistency.
- Define retention and deletion policies for profile data, evidence, and audit events.
- Before running multiple API instances, migrate to a transactional shared database and test concurrent writes. Do not horizontally scale the current SQLite-backed deployment as-is.

## Delivery gates

| Gate | Required evidence |
|---|---|
| Identity | OIDC integration, session security, ownership, and authorization tests |
| Environment isolation | Two concurrent attempts prove filesystem, process, network, and evidence separation |
| Network containment | Tests prove no internet egress and no access to host or application networks |
| Lifecycle | Timeout, cancellation, crash recovery, orphan cleanup, and quota tests |
| Data safety | Backup/restore test, retention policy, and audit integrity checks |
| Release review | Threat model, dependency and image review, configuration review, and operator runbook |

## Release boundary

Until all delivery gates pass, NetOps Lab remains a local single-instance learning demo. Do not describe it as a production multi-tenant cyber range, a registered-account platform, or a per-learner isolated execution service.
