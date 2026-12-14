# Cyber Range Security Model

## Current application boundary

The current NetOps Lab backend is an in-memory simulator. Its metrics, devices, links, faults, and incidents are synthetic. The optional Containerlab connector is an inventory-only integration and must remain separate from learner execution.

This document describes mandatory controls for future cyber-range execution. It does not state that these controls have already been implemented.

## Threat model

Treat learner actions, challenge content, downloaded artifacts, guest operating systems, container images, and telemetry as untrusted. The range must assume that a learner may intentionally attempt to escape the lab, reach external systems, exhaust resources, or access another learner's data.

## Mandatory controls before enabling execution

### Isolation
- Use a dedicated lab network with no route to production, the host LAN, cloud metadata endpoints, or the public Internet by default.
- Deny outbound traffic at the hypervisor/network policy layer; application-level checks alone are insufficient.
- Do not use host networking.
- Do not mount the Docker socket, host root, home directories, SSH agent sockets, or cloud credentials into learner environments.
- Do not run learner workloads as privileged containers.
- Use disposable per-attempt namespaces and separate storage.

### Authorization and scope
- Every target must be provisioned by the orchestrator and registered to one attempt.
- Enforce target allowlists in the execution layer, not only in the UI.
- Reject arbitrary target addresses, external URLs, and user-supplied callback destinations.
- No scanning, exploitation, or credential testing against public or third-party systems.
- Red Team tooling must operate only against the explicitly assigned lab targets.

### Secrets and identity
- Do not place reusable secrets in images, repositories, logs, screenshots, or mission manifests.
- Use short-lived per-attempt credentials when authentication is required.
- Redact tokens, passwords, cookies, private keys, and sensitive environment variables from output.
- Never reuse credentials between attempts.

### Resource and lifecycle safety
- Set CPU, memory, storage, process, and wall-clock limits.
- Apply provisioning timeouts and bounded retries.
- Always attempt teardown on completion, error, cancellation, and expiry.
- Keep a visible operator alert for orphaned resources or failed cleanup.
- Snapshot known-good baselines and verify reset before reuse.

### Evidence and privacy
- Store only evidence required to assess the mission.
- Scope evidence to one attempt and enforce access control.
- Apply retention and deletion policies.
- Sanitize terminal output and uploaded artifacts.
- Do not collect host data or unrelated user files.

## Release gates

No execution adapter may be enabled until all of the following have automated tests:

1. A learner cannot reach a host-LAN or public test endpoint.
2. A learner cannot access another attempt's target or evidence.
3. Container privilege escalation paths are not exposed by configuration.
4. CPU, memory, storage, and runtime limits are enforced.
5. Cancellation and failure trigger teardown.
6. Teardown failure is surfaced and does not produce a successful mission result.
7. Reset returns the target to a verified baseline.
8. Logs redact test secrets.
9. The application rejects targets outside the provisioned scope.

## Safe development rule

The current exact-command runner is a narrow local-only exception: it does not expose a shell, arbitrary arguments, pipes, redirects, user-supplied targets, or remote command execution. Do not expand it or expose it publicly until the remaining per-attempt identity, isolation, evidence, lifecycle, and cleanup gates pass. Never add arbitrary shell execution or learner-supplied targets to the public API.
