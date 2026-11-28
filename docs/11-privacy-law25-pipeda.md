# 11. Privacy angle: Quebec Law 25 and PIPEDA

Most organisations in Quebec deal with both Quebec's private-sector privacy law (as amended by Law 25) and PIPEDA. I'm not a lawyer. This page is about how the security work in this lab connects to the incident obligations in those laws, not legal advice.

## The two obligations that touch security operations

**Quebec (private sector act, Law 25 amendments).** A business has to keep a register of confidentiality incidents. If an incident presents a "risk of serious injury", it has to promptly notify the Commission d'accès à l'information (CAI) and the people whose information was involved.

**PIPEDA.** An organization has to keep a record of every breach of security safeguards involving personal information for 24 months. Breaches that pose a "real risk of significant harm" must be reported to the Privacy Commissioner of Canada and the affected individuals notified. The risk assessment looks at how sensitive the information is and how likely it is to be misused.

## Where the lab fits

| Obligation | What the security team has to provide | Where it comes from in this lab |
|---|---|---|
| Know an incident happened | Detection and alerting | Sentinel analytics rules (doc 02) |
| Work out what was accessed and when | Sign-in logs, audit logs, timeline | `SigninLogs`, `AuditLogs`, incident comments (doc 03) |
| Assess the risk | Facts: which accounts, did the attacker succeed, what data those accounts can reach | Investigation queries in doc 03 |
| Keep the register / record | A written entry per incident, kept long enough | Incident records in doc 03; Log Analytics retention |
| Show it was handled | Containment and recovery actions, with dates | Incident comments, session revocations, closing classification |

## One thing I noticed about retention

The Log Analytics workspace keeps data for its configured retention (the default for this workspace is 30 days interactive). PIPEDA wants breach records kept for 24 months. The *record* doesn't have to be raw logs, but it has to contain enough to show how the decision was made. So a real SOC needs both: long enough log retention, or an archive tier, and an incident write-up that doesn't depend on the logs still existing.

## Example register entry (lab, fictional)

Written for the password spray in doc 03 as if a real user had been targeted:

| Field | Entry |
|---|---|
| Date detected | 2026-11-17 |
| Description | Password spray from one IP against 5 accounts over about 10 minutes |
| Personal information involved | None confirmed. No successful sign-in from the source IP |
| Risk of serious injury / RROSH | Assessed as no: no successful authentication, no data accessed |
| Notifications | Not required on that assessment |
| Measures taken | Sessions revoked, passwords reset for targeted accounts, MFA confirmed |
| Prepared by / date | (example entry, not a real incident) |

## In production I would

- Agree with the privacy officer in advance on what the SOC hands over during an incident, so the risk assessment isn't waiting on ad-hoc queries.
- Set log retention to match the longest record-keeping requirement, or archive.
- Keep the incident write-up template aligned with what the regulator expects to see in a register entry.
