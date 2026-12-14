# Lab 01 — Topology Basics

**Level:** Beginner · **Time:** ~10 minutes · **Status:** Available

## What you'll learn

- List simulated network devices.
- Inspect one device and its interfaces.
- Understand links and the topology snapshot.

## Step 1 — Inspect the full topology

```bash
curl -s http://127.0.0.1:8000/api/v1/topology | jq
```

**What it does:** Returns the current simulated devices, links, and active faults.  
**How it works:** The API reads the in-memory simulator snapshot.

## Step 2 — List devices

```bash
curl -s http://127.0.0.1:8000/api/v1/devices | jq
```

**What it does:** Lists the seeded routers, switches, firewall, and servers.  
**How it works:** Each device includes its ID, type, state, metrics, and interfaces.

## Step 3 — Inspect one device

```bash
curl -s http://127.0.0.1:8000/api/v1/devices/rtr-core | jq
```

**What it does:** Shows the core router record.  
**How it works:** Replace `rtr-core` with any ID returned in Step 2.

## Expected result

- Device records with `id`, `type`, `status`, and `interfaces`.
- Link records with source/target devices and link state.

## Next

[Lab 02 — Fault Injection](../02-fault-injection/)
