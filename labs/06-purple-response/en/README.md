# Lab 06 — Purple Team Cross-Team Validation

**Level:** Advanced · **Status:** Available — one validation scenario

## Objective

Correlate a fictional authorized Red Team test record with a Blue Team alert, match the detection rule, and choose a safe validation step inside the training lab.

## Run the exercise

1. Start the project from the repository root with `docker compose up --build`.
2. Open the NetOps Lab workspace and select English.
3. Find **Cross-team validation** inside the Mission Center.
4. Review the synthetic evidence, answer all three questions, and submit.
5. Review the score, feedback, and awarded XP.

## API endpoints

- `GET /api/v1/purple/scenarios` — list scenarios.
- `GET /api/v1/purple/scenarios/purple-ssh-detection-validation-001` — retrieve scenario details and evidence.
- `POST /api/v1/purple/scenarios/purple-ssh-detection-validation-001/validate` — submit and validate answers.
- `POST /api/v1/purple/scenarios/purple-ssh-detection-validation-001/closeout` — assess containment, recovery, and reporting.
- `GET /api/v1/purple/scenarios/purple-ssh-detection-validation-001/report` — generate the post-exercise report.

Correct submission example:

```json
{
  "red_finding": "RED-TEST-014",
  "blue_detection": "NET-001",
  "validation_action": "correlate_evidence_and_retest_in_isolated_range"
}
```

The exercise has two stages: correlate Red Team evidence with the detection rule and validate a safe retest (175 XP), then choose safe containment, verify recovery, and complete the report (75 XP). The closeout stage is available only after passing stage one. Assessment results and reports are stored in SQLite under an anonymous browser profile and survive API restarts. Clearing the browser cookie loses access to that profile; there is no login or cross-device recovery.

## Safety and implementation boundaries

- All evidence and activity are fictional and training-only.
- The exercise does not scan, exploit, block, or modify real systems.
- Automated containment simulation and a post-exercise report are not implemented yet.
- This is one Purple Team validation exercise, not a production-grade integrated Purple Team platform.

