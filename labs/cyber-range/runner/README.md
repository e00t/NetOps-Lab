# Isolated Linux runner

This folder contains the first real command-execution component for NetOps Lab.

## Scope

- A dedicated disposable Linux container runs actual, pre-approved Linux utilities. Its SSH host key is generated at container startup inside the temporary filesystem and is not baked into the image.
- Commands are exact allowlist entries. The API does not accept shell expressions, pipes, redirects, arbitrary paths, or arbitrary arguments.
- Process execution uses an argument array with `shell=False`, a four-second timeout, a fixed working directory, a fixed environment, and bounded output.
- The initial exercise provides synthetic SSH authentication logs and an SSH daemon configuration file.
- `harden-ssh` applies a fixed remediation template and validates it with `sshd -t`. If validation fails, the original configuration is restored.
- `reset-lab` restores the synthetic log and the vulnerable baseline configuration.
- The API can independently query the sanitized SSH settings and re-run `sshd -t`; the challenge evaluator awards XP only when the settings are hardened and the configuration validates.

## Container boundary

Docker Compose runs this service on a dedicated internal network with no published host port and no internet egress. It runs as an unprivileged user with a read-only root filesystem, a small writable temporary filesystem, all Linux capabilities dropped, no-new-privileges, CPU/memory/PID limits, and no host mounts or Docker socket.

The API service is the only peer on the internal network. It proxies a fixed command request to the runner; it does not accept a runner URL from the browser.

## Important limitations

This is a single shared, local training container, not a multi-tenant service. It is suitable for a local single-learner demonstration only. Do not expose it as a public service or use it for multiple untrusted learners. Attempts and temporary lab files are not durable and reset when the container is recreated.

The exercise validates and edits an SSH configuration file; it does not start or reload an SSH daemon, connect to real machines, or change host networking. No arbitrary shell is exposed.
