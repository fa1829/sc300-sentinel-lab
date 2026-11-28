# Microsoft identity and security operations lab

A hands-on lab built on trial licences: Entra ID sign-in and audit logs flow into Microsoft Sentinel, KQL analytics rules turn them into incidents, a Logic Apps playbook responds automatically, and Power BI reports on the same data.

One tenant, a handful of test users, attacks I generated myself. The tools are the ones organisations run in production; the scale isn't. Every doc ends with what I would do differently with real users.

![Lab pipeline](diagrams/pipeline.png)

## How it works

**1. Identity.** An Entra ID tenant with test users on an Entra ID P2 trial. Users sign in, fail, change passwords and enrol in MFA, and a privileged role is assigned and removed through PIM.

**2. Collection.** A diagnostic setting streams `SigninLogs`, `NonInteractiveUserSignInLogs` and `AuditLogs` into a Log Analytics workspace (Canada Central, 1 GB/day cap). Sign-in logs need P1 or P2; without the licence the table never appears.

**3. Detection.** Three scheduled analytics rules in Microsoft Sentinel, written in KQL. Alerts become incidents in the Microsoft Defender portal.

| Rule | Logic | MITRE ATT&CK | Tested |
|---|---|---|---|
| [Password spray](detections/password-spray.kql) | One source with bad-password failures (`50126`) against 5 or more distinct accounts in a 30-minute window | T1110 | Yes: fired at 5 and 6 accounts, stayed quiet at 3 |
| [Privileged role assigned](detections/privileged-role-assigned.kql) | A completed add-to-role event for a high-privilege Entra role. Role and user are picked out of `TargetResources` by type, because PIM events put them in a different order | T1098 | Yes |
| [Impossible travel](detections/impossible-travel.kql) | Each successful sign-in compared with the same user's previous one (`prev()`); a different country within 60 minutes; summarised to one row per user | T1078 | Query tested with a VPN sign-in from a second country; rule deployed |

Each rule's design, test and weaknesses are in [docs/02-detections.md](docs/02-detections.md).

**4. Investigation.** Each incident is worked from a runbook: a timeline built with KQL, a decision on what happened, containment for a real account, classification and closure. See [docs/03-incident-triage.md](docs/03-incident-triage.md).

**5. Response (SOAR).** An automation rule runs a Logic Apps playbook on every new password-spray incident. The playbook comments a triage checklist on the incident, and the rule tags it and assigns an owner. Tested end to end: a fresh spray produced incident #32, which was commented, tagged and assigned with no manual step.

**6. Reporting.** Power BI connects straight to the workspace through a KQL query exported as a Power Query (M) script. Published to the Power BI service, with data-source credentials set so the service can refresh it. See [docs/05-powerbi-pipeline.md](docs/05-powerbi-pipeline.md).

## Screenshots

| | |
|---|---|
| ![Power BI report](screenshots/01-identity-monitoring.png) | ![Impossible-travel hunting](screenshots/03-impossible-travel-hunting.png) |
| Sign-in report built from `SigninLogs` | Impossible-travel query: one row per user |
| ![Playbook run](screenshots/07-playbook-success.png) | ![Automation rule](screenshots/06-automation-rule.png) |
| Playbook run from an incident | Automation rule that triggers it |

All screenshots, with descriptions: [screenshots/](screenshots/).

## What went wrong, and what it taught me

The useful part of a lab is the part that breaks. The full list is in [docs/04-lessons-learned.md](docs/04-lessons-learned.md). The ones I'd bring up first:

- **Entra roles and Azure RBAC are separate.** Global Administrator could not read the Log Analytics workspace. Power BI got "access forbidden" until the account had Log Analytics Reader on the workspace.
- **PIM changes the shape of audit events.** Twice, once in a rule and once in an investigation query, I read `TargetResources[0]` as the user. In PIM events it's the role.
- **A correct rule can still create noise.** A lookback longer than the run interval raised about 20 incidents for one event. Matching the two and turning on alert grouping fixed it.
- **One IP isn't one source.** My own laptop appeared as several IPv6 addresses inside one /64, and as an IPv4 address on another day. A per-IP spray rule can be dodged the same way.
- **One trip, four alerts.** Two live sessions in two countries bounced the travel query back and forth. Summarising per user fixed it, and the bouncing turned out to be the stronger signal.
- **A dashboard can look right and be wrong.** A DAX filter-context bug showed failed sign-ins under "Success". `KEEPFILTERS` fixed it.
- **A new tenant can be missing Microsoft's own pieces.** Granting playbook permissions failed until the UnifiedActions service principal was created with `az ad sp create`.

## Status

| Area | Status |
|---|---|
| Entra ID logs into Sentinel | Done |
| Three analytics rules, tested | Done |
| Rule tuning (lookback, alert grouping) | Settings changed after the duplicate-incident problem; not yet observed over a long period. IPv6 /64 version written, not deployed |
| Incident investigation and closure | Incidents #1 (spray) and #28 (privileged role) investigated and written up |
| SOAR: playbook and automation rule | Done, tested end to end |
| Power BI report, published to the service | Done |
| Conditional Access, PIM just-in-time, custom RBAC ([08](docs/08-identity-zero-trust.md)) | Planned |
| Defender for Cloud ([09](docs/09-defender-for-cloud.md)) | Planned |
| Network security ([10](docs/10-network-security.md)) | Planned. WAF, Azure Firewall and DDoS Protection designed only, not deployed (cost) |
| Privacy: Law 25 / PIPEDA mapping ([11](docs/11-privacy-law25-pipeda.md)) | Written |

![Coverage by layer](diagrams/coverage.png)

## Repository layout

```
docs/          write-ups, numbered roughly in the order I did things
detections/    KQL for each analytics rule, plus hunting and investigation queries
powerbi/       DAX measures and report layout
playbooks/     where the exported Logic App definition goes
sample-data/   sanitised query output used to check the rules
diagrams/      pipeline and coverage diagrams, and the scripts that draw them
screenshots/   redacted evidence
```

| Doc | Topic |
|---|---|
| [00](docs/00-why-this-lab.md) | Why I built this |
| [01](docs/01-environment-setup.md) | Environment setup, including the wrong turns |
| [02](docs/02-detections.md) | Detection rules: logic, tests, tuning, weaknesses |
| [03](docs/03-incident-triage.md) | Incident response runbook, incident records, SOAR |
| [04](docs/04-lessons-learned.md) | Lessons learned |
| [05](docs/05-powerbi-pipeline.md) | Log Analytics to Power BI |
| [06](docs/06-learning-roadmap.md) | Learning roadmap and what each trial allows |
| [07](docs/07-kql-notes.md) | KQL patterns and sign-in result codes |
| [08](docs/08-identity-zero-trust.md)–[12](docs/12-cost-and-cleanup.md) | Planned phases, privacy, cost and teardown |

## Limits

Six test users, one household's network, trial licences, attacks I generated. Thresholds are sized for that. Nothing here has seen real user traffic, so there are no real false-positive rates. The Azure environment is torn down in December 2026 when the trial credit ends; the queries, write-ups and sanitised data stay here. Tenant names, IP addresses and resource IDs are removed or replaced throughout.

## Author

Faisal. MASc in Information Systems Security, Concordia University (2026). About 16 years in telecommunications before that.
