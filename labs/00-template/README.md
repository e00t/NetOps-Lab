# Lab XX — Title

**Level:** Beginner / Intermediate / Advanced  
**Time:** ~15 minutes  
**Status:** Draft template

## Learning objectives

- Objective 1
- Objective 2

## Prerequisites

- NetOps Lab running locally.
- `curl` available; `jq` is optional.
- Confirm every endpoint against `http://127.0.0.1:8000/docs`.

## Steps

### Step 1 — Inspect the baseline

```bash
curl -s http://127.0.0.1:8000/health
```

**What it does:** Checks API availability.  
**How it works:** Sends an HTTP GET request to the health endpoint.

### Step 2 — Perform the exercise

Replace this section only with verified endpoints and valid request bodies.

## Expected result

Describe observable output without promising unsupported behavior.

## Reset

Use only a reset endpoint that exists in the current API:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/lab/reset
```

## Next

Link to the next implemented lab.
