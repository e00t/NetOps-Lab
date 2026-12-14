# Lab 02 — Fault Injection

**Level:** Beginner · **Time:** ~15 minutes · **Status:** Available

## What you'll learn

- Record the baseline state.
- Inject a simulated device failure.
- Observe the resulting device and event state.
- Restore the baseline.

## Step 1 — Record the baseline

```bash
curl -s http://127.0.0.1:8000/api/v1/devices | jq '[.[] | {id, status}]'
```

## Step 2 — Inject a simulated device-down fault

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/faults \
  -H "Content-Type: application/json" \
  -d '{"target_id":"srv-app","fault_type":"device_down"}' | jq
```

**What it does:** Marks the selected simulated device offline and updates connected link state.  
**How it works:** The request is validated by the API and applied to the in-memory simulator. No real device is contacted.

## Step 3 — Verify the state and event

```bash
curl -s http://127.0.0.1:8000/api/v1/devices/srv-app | jq '{id, status, interfaces}'
curl -s http://127.0.0.1:8000/api/v1/events | jq '.[0:5]'
```

## Step 4 — Reset the simulator

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/lab/reset | jq
```

**Note:** Reset restores the core simulator. It does not imply that independent traffic or detection add-on histories are cleared.

## Expected result

The application server becomes `offline`; after reset it returns to the baseline state.

## Next

[Lab 03 — Event Triage](../03-event-triage/)
