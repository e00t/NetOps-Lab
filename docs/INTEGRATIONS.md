# Optional lab integrations

NetOps Lab remains a safe, in-memory network operations simulator by default. The dashboard currently displays an informational catalog for Containerlab, GNS3, and EVE-NG. No external connection is made by this release.

## Supported platforms

| Platform | Best suited for | Official documentation |
|---|---|---|
| Containerlab | Container-based network operating systems, topology-as-code, repeatable labs | https://containerlab.dev/ |
| GNS3 | Graphical network emulation, appliance-based topologies, protocol practice | https://docs.gns3.com/ |
| EVE-NG | Larger multi-vendor virtual network labs | https://www.eve-ng.net/ |

## Current integration status

- Catalog metadata is served by `GET /api/v1/integrations`.
- Every provider is explicitly marked `not_connected`.
- There is no API client, host discovery, command execution, deployment, packet capture, or credential storage.
- The UI links to official documentation only.

## Planned connector architecture

Future integrations must be opt-in, implemented behind provider-specific adapters, and disabled unless explicitly configured by the operator. Credentials must be supplied outside source control (for example through local environment configuration or a dedicated secret manager). Do not expose lab management endpoints to the public internet. Require authentication, authorization, TLS verification, request timeouts, audit events, and explicit confirmation before destructive operations.

### Recommended implementation order

1. Containerlab: read-only health and topology inspection first; lifecycle operations later behind explicit confirmation. The official Containerlab API server runs on the Linux host that owns the container runtime and provides authenticated API access.
2. GNS3: optional server connection with read-only project and node inventory before any start/stop actions.
3. EVE-NG: optional server connection with read-only lab inventory before any lifecycle actions.

Never assume the host is trusted just because it is on a private network. Never store provider passwords or tokens in the repository, browser local storage, logs, or screenshots.

## Containerlab starter topology

A minimal sample is provided in `labs/containerlab/netops-demo.clab.yml`. It is a template for a separately installed Containerlab host; NetOps Lab does not deploy it. Review resource requirements and container image availability before running it.
