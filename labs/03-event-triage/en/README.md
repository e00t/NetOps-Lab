# Lab 03 — Event Triage

**Level:** Intermediate · **Time:** ~20 minutes · **Status:** Available

## What you'll learn

- Read the event log.
- Filter events by severity and category.
- Correlate an event with a device.

## Step 1 — Retrieve recent events

```bash
curl -s http://127.0.0.1:8000/api/v1/events | jq '.[0:20]'
```

**What it does:** Displays up to 20 newest events from the in-memory event list.  
**How it works:** The endpoint currently returns the full list; jq selects the first 20 entries. There is no server-side `limit` query parameter.

## Step 2 — Filter critical events

```bash
curl -s http://127.0.0.1:8000/api/v1/events | jq '[.[] | select(.severity=="critical")]'
```

Available severities are `info`, `warning`, and `critical`.

## Step 3 — Correlate events with a device

```bash
curl -s http://127.0.0.1:8000/api/v1/events | jq '[.[] | select(.device_id=="srv-app")]'
```

**What it does:** Shows events associated with the application server.  
**How it works:** Filters the returned event array by `device_id`.

## Expected result

A time-ordered event list with severity, category, message, timestamp, and optional device ID.

## Next

[Lab 04 — API Automation](../04-api-automation/)
