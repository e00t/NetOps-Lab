# Architecture

The React + TypeScript client communicates with FastAPI over HTTP/JSON. FastAPI owns the in-memory virtual network state through a deterministic `LabSimulator`. Learner assessment progress and Purple Team results are stored separately in SQLite under anonymous browser-scoped sessions.

The simulator starts with five synthetic devices and four logical links. A validated fault request updates simulated properties, records an event, and creates an incident. Reset recreates the baseline topology.

## Safety boundary

There is no network discovery, raw socket use, SSH, SNMP, ICMP, shell execution, or device-management integration. Metrics, identifiers, faults, and links are synthetic. The app does not require API keys or external service credentials.

## Known behavior

Resolving an active fault currently restores the entire lab baseline, including clearing the event and incident history. This is intentionally explicit in the UI and API response.
