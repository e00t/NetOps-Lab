# Cyber Range Workspace

This directory is reserved for versioned, reviewable lab definitions.

A lab definition must include:
- A unique ID and version.
- A written scope and learning objective.
- Exact images and pinned versions/digests.
- Explicit network policy and resource limits.
- Provisioning, health checks, teardown, and reset procedures.
- Machine-verifiable success criteria.
- Tests for expected success, invalid input, isolation, and cleanup.

## Current status

No executable cyber-range lab is published here yet. The current application remains an in-memory network simulator. Do not add an image or compose file that launches learner workloads until the isolation and release gates in [the security model](../../docs/CYBER_RANGE_SECURITY.md) are implemented and tested.

The first planned lab is a disposable Linux service investigation and hardening exercise. It will use actual local services and logs in an isolated container, with no public exposure or outbound network access.
