# Lab 04 — API Automation

**Level:** Intermediate · **Time:** ~20 minutes · **Status:** Available

## What you'll learn

- Automate a safe simulator fault/observe/reset cycle.
- Save JSON responses as evidence.
- Stop on an HTTP or command failure.

## Step 1 — Create a small Bash script

```bash
cat > run_lab.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
BASE="http://127.0.0.1:8000"

echo "== baseline =="
curl --fail --silent --show-error "$BASE/api/v1/devices" -o baseline.json

echo "== inject simulated fault =="
curl --fail --silent --show-error -X POST "$BASE/api/v1/faults" \
  -H "Content-Type: application/json" \
  -d '{"target_id":"srv-app","fault_type":"high_latency","value":120}' \
  -o fault.json

echo "== capture events =="
curl --fail --silent --show-error "$BASE/api/v1/events" -o events.json

echo "== reset simulator =="
curl --fail --silent --show-error -X POST "$BASE/api/v1/lab/reset" -o reset.json

echo "Completed. Evidence saved in JSON files."
EOF
chmod +x run_lab.sh
```

**What it does:** Creates a script that records the baseline, injects a simulated latency fault, captures events, and resets the simulator.  
**How it works:** `curl --fail` returns a failure for HTTP error responses; `set -euo pipefail` stops the script on command or pipeline errors.

## Step 2 — Run the script

```bash
./run_lab.sh
```

## Step 3 — Inspect the evidence

```bash
jq 'length' baseline.json
jq '.[0:5]' events.json
cat fault.json
cat reset.json
```

## Expected result

Four JSON files are created. The simulator is reset at the end.

## Safety note

Run this only against your local NetOps Lab API. The fault is an in-memory simulation, not a real network impairment.

## Next

[Lab 05 — Attack Playbook (planned)](../05-attack-playbook/)
