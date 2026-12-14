# Lab 06 — Purple Team Response

**Level:** Advanced · **Status:** Planned — not executable

## Purpose

This future exercise will connect a deterministic simulated activity, defensive detection, analyst decisions, and a post-exercise report.

## Current implementation boundary

The current API does not expose `/api/v1/scenarios`, a scenario start endpoint, a scenario-specific alert stream, or a response/report endpoint. There is no integrated Purple Team scenario engine yet.

The synthetic traffic generator and Mini SIEM are separate modules. Detection creates alerts from synthetic flow records; it does not automatically contain threats or execute response actions.

Do not use commands from older drafts that reference `/api/scenarios`.

## Planned learning objectives

- Generate a bounded synthetic activity sequence.
- Analyze the resulting alerts.
- Choose and justify a simulated containment decision.
- Verify recovery and produce an after-action report.

## Current alternative

Use the [Traffic Center and Detection Engine](../../README.md) together with the [SOC Mission Center](../../cyber-range/README.md). These are separate capabilities today, not one integrated scenario.
