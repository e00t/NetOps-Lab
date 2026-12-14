# Optional lab integrations

NetOps Lab is an in-memory network operations simulator by default. Containerlab now has an optional, read-only API connector. GNS3 and EVE-NG remain documentation-only entries until their adapters are implemented.

## Containerlab read-only connector

The connector talks to the official `clab-api-server` API. It performs only:
1. `POST /login` to obtain a short-lived JWT in backend memory.
2. `GET /api/v1/labs` to retrieve the current user's lab inventory.

It does not deploy, destroy, start, stop, configure, or execute commands on labs or nodes. The token is not returned to the browser, written to disk, or logged. Only a sanitized lab name and status are sent to the dashboard.

### Configure

1. Install and run `clab-api-server` on the Linux host that owns the Containerlab runtime. Follow the [official API server guide](https://containerlab.dev/manual/api-server/).
2. Create a local `.env` file from `.env.example`. Do not commit `.env`.
3. Set `NETOPS_CLAB_API_URL`, `NETOPS_CLAB_USERNAME`, and `NETOPS_CLAB_PASSWORD`.
4. For Docker Compose, the host API endpoint may be reachable as `https://host.docker.internal:8090`. Ensure the API server is bound to an address reachable from the Docker host bridge and protected by host firewall rules. Do not expose it to the public internet.
5. Keep TLS certificate verification enabled. If the API server uses a self-signed certificate, install its issuing CA into the backend container's trusted CA store. The optional `NETOPS_CLAB_CA_FILE` setting can point to a CA bundle mounted read-only into the API container.
6. Restart the API service and use **Check connection** on the Containerlab card.

The backend accepts plain HTTP only for loopback URLs (`localhost`, `127.0.0.1`, or `::1`). Remote endpoints must use HTTPS. The client enforces a five-second timeout and a one-megabyte response limit.

### Environment variables

| Variable | Purpose |
|---|---|
| `NETOPS_CLAB_API_URL` | Base URL of the Containerlab API server |
| `NETOPS_CLAB_USERNAME` | Linux user authorized by the API server |
| `NETOPS_CLAB_PASSWORD` | Password for that Linux user; keep only in local environment secrets |
| `NETOPS_CLAB_CA_FILE` | Optional path to a trusted CA bundle inside the backend container |

Do not use a superuser account if a least-privilege `clab_api` account is sufficient. Never put credentials in source code, browser storage, screenshots, issue reports, or logs.

### API endpoint

`GET /api/v1/integrations/containerlab/status` returns configuration state, connection state, a safe status message, and a sanitized list of labs. It never returns credentials or access tokens.

## Other platforms

| Platform | Best suited for | Current status | Official documentation |
|---|---|---|---|
| Containerlab | Container-based network operating systems, topology-as-code, repeatable labs | Read-only inventory connector | https://containerlab.dev/ |
| GNS3 | Graphical network emulation, appliance-based topologies, protocol practice | Documentation link only | https://docs.gns3.com/ |
| EVE-NG | Larger multi-vendor virtual network labs | Documentation link only | https://www.eve-ng.net/ |

Future GNS3 and EVE-NG adapters must follow the same opt-in, least-privilege, read-only-first design. Any lifecycle or configuration action requires separate authentication, authorization, audit logging, and explicit operator confirmation.

## Containerlab starter topology

A minimal sample is provided in `labs/containerlab/netops-demo.clab.yml`. It is a template for a separately installed Containerlab host; NetOps Lab does not deploy it. Review resource requirements and image availability before running it.
