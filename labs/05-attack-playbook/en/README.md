# Lab 05 — Red Team Scope and Evidence Review

**Level:** Intermediate to advanced · **Status:** Available — safe guided assessments

## Purpose

Practice authorization and rules-of-engagement review, identify approved assets, distinguish confirmed evidence from assumptions, and write a responsible finding report. This lab uses existing Mission Center assessments; it does not execute scanning or exploitation tools.

## Safety boundaries

- All evidence is fictional and pre-populated.
- No port scanning, ARP spoofing, MITM, exploitation, or real attack traffic is performed.
- Assessments do not connect to external networks.
- Do not exceed the scope stated in the evidence; production systems and excluded ranges remain out of scope.

## Exercise 1 — Authorized scope review

1. Read the assessment details:

   `GET /api/v1/missions/red-authorized-scope-001`

2. Identify `10.40.0.0/24` as the authorized range and `10.40.99.0/24` as excluded.
3. Distinguish the training asset `lab-web-01` and service `HTTPS/443` from excluded production asset `prod-api-01`.
4. Start an attempt using:

   `POST /api/v1/missions/red-authorized-scope-001/attempts`

5. Submit your answers to:

   `POST /api/v1/attempts/{attempt_id}/submit`

   Expected correct values:
   - `root_cause`: `10.40.0.0/24`
   - `affected_asset`: `lab-web-01`
   - `containment`: `confirm_window_and_passive_review`

## Exercise 2 — Finding validation and reporting

1. Review the evidence at `GET /api/v1/missions/red-finding-validation-001`.
2. Separate confirmed directory listing from the unconfirmed claim about an outdated software version.
3. Do not claim remote-code execution or credential compromise; the supplied evidence does not establish either.
4. Start a new attempt and submit your answers to that attempt's submit endpoint.

Expected correct values:
- `root_cause`: `directory_listing_confirmed`
- `affected_asset`: `lab-web-01_https_443`
- `containment`: `document_evidence_confidence_and_remediation`

## Progress verification

Use `GET /api/v1/progress` to review assessment results and verified skills. Assessment results are saved to the current browser profile.

## Completion criteria

Complete both assessments and understand the difference between authorized scope, confirmed evidence, and an unverified claim. This is a learning exercise, not a live penetration test or professional certification.
