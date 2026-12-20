# Skill-to-Assessment Coverage

This document maps the 16 Skill Tree entries to the existing assessments. A mapping means a passed assessment can mark the skill as verified; it does **not** mean every skill has a separate standalone exam.

| Skill ID | Skill | Current assessment evidence |
|---|---|---|
| `net-basics` | Network Foundations | `network-dhcp-triage-001` |
| `net-ops` | Network Operations | `network-dhcp-triage-001` |
| `net-packet` | Traffic Analysis | `network-traffic-analysis-001` |
| `net-defense` | Network Hardening | Linux SSH hardening verification |
| `red-method` | Assessment Methodology | `red-authorized-scope-001` |
| `red-discovery` | Lab Reconnaissance | `red-authorized-scope-001` |
| `red-validation` | Vulnerability Validation | `red-finding-validation-001` |
| `red-report` | Technical Reporting | `red-finding-validation-001` |
| `blue-logs` | Log Fundamentals | `soc-ssh-triage-001` |
| `blue-detect` | Detection & Triage | `soc-ssh-triage-001` |
| `blue-investigate` | Incident Investigation | `soc-ssh-triage-001` |
| `blue-contain` | Containment & Eradication | `soc-containment-planning-001` |
| `rec-backup` | Backup Principles | `recovery-backup-validation-001` |
| `rec-integrity` | Integrity Verification | `recovery-backup-validation-001` |
| `rec-restore` | Service Restoration | `recovery-backup-validation-001` |
| `rec-drill` | Disaster Recovery Drill | `recovery-dr-drill-001` |

## Interpretation

- All 16 skills have at least one current assessment or verification mapping.
- Several skills intentionally share one broader assessment because the exercise evaluates a connected workflow.
- The Skill Tree also supports local self-study marks. Those marks are self-reported and are not assessment verification.
- Purple Team validation and closeout contribute separate XP and scenario completion, but do not add another Skill Tree skill ID.
- These exercises use synthetic evidence and local lab behavior. They do not provide professional certification or validate competence on production networks.

## Future quality improvements

Add a dedicated assessment only where it tests a distinct practical outcome that is not already measured. Avoid creating repetitive quizzes solely to make the assessment count match the skill count.
