# Security Policy

## Scope

NetOps Lab is an educational simulator. It does not connect to real network devices, perform discovery, send test traffic, or execute device commands.

## Reporting a vulnerability

Please do not publish credentials, personal information, or exploitable details in a public issue. Use GitHub's private vulnerability reporting feature for this repository if it is enabled. Otherwise, contact the maintainers privately through the repository owner's verified GitHub contact channel.

## Safe configuration

- Keep the Docker Compose port bindings on `127.0.0.1` for local-only use.
- Do not commit API keys, tokens, passwords, certificates, private keys, or environment files.
- If future integrations require credentials, load them from environment variables or a dedicated secret manager.
- Review any change that introduces network access or external integrations before merging.
- This project has no production authentication or authorization layer and should not be exposed directly to the public internet.
