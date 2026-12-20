# Skill-to-Assessment Coverage

This document maps the 16 Skill Tree entries to the existing assessments. A mapping means a passed assessment can mark the skill as verified; it does **not** mean every skill has a separate standalone exam.

| Skill ID | Skill | Current assessment evidence |
|---|---|---|
| `net-basics` | Network Foundations | `network-dhcp-triage-001` |
| `net-ops` | Network Operations | `network-dhcp-triage-001` |
| `net-packet` | Network Flow Analysis | `network-traffic-analysis-001` |
| `net-defense` | SSH Hardening | Linux SSH hardening verification |
| `red-method` | Assessment Methodology | `red-authorized-scope-001` |
| `red-discovery` | Authorized Asset Review | `red-authorized-scope-001` |
| `red-validation` | Evidence-Based Finding Validation | `red-finding-validation-001` |
| `red-report` | Technical Reporting | `red-finding-validation-001` |
| `blue-logs` | Log Fundamentals | `soc-ssh-triage-001` |
| `blue-detect` | Detection & Triage | `soc-ssh-triage-001` |
| `blue-investigate` | Incident Investigation | `soc-ssh-triage-001` |
| `blue-contain` | Containment Planning | `soc-containment-planning-001` |
| `rec-backup` | Backup Principles | `recovery-backup-validation-001` |
| `rec-integrity` | Integrity Verification | `recovery-backup-validation-001` |
| `rec-restore` | Restore Readiness | `recovery-backup-validation-001` |
| `rec-drill` | Disaster Recovery Planning | `recovery-dr-drill-001` |

## Interpretation

- All 16 skills have at least one current assessment or verification mapping.
- Several skills intentionally share one broader assessment because the exercise evaluates a connected workflow.
- The Skill Tree also supports local self-study marks. Those marks are self-reported and are not assessment verification.
- Purple Team validation and closeout contribute separate XP and scenario completion, but do not add another Skill Tree skill ID.
- These exercises use synthetic evidence and guided scenarios. Passing verifies scenario reasoning, not execution of live operations on real systems. They do not provide professional certification or validate competence on production networks.

## Future quality improvements

Add a dedicated assessment only where it tests a distinct practical outcome that is not already measured. Avoid creating repetitive quizzes solely to make the assessment count match the skill count.
