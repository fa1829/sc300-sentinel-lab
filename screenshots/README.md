# Screenshots

Taken from the lab tenant. Account names, IP addresses, subscription and run IDs, and the browser address bar are blacked out.

| File | What it shows |
|---|---|
| `01-identity-monitoring.png` | Power BI report built from `SigninLogs`: totals, sign-ins per hour by outcome, failures per account and per source. Snapshot from 2026-11-17, the day of the first password spray (the spike on the left). |
| `02-analytics-rules.png` | The three scheduled analytics rules in Sentinel, with the impossible-travel rule's settings: runs every hour, looks back two hours. Taken just after creating it, before I turned alert grouping on. |
| `03-impossible-travel-hunting.png` | The impossible-travel query in Advanced hunting, summarised to one row per user: four country changes (CA→NL and back) for one test account in about 16 minutes. |
| `04-playbooks.png` | The playbook in the Defender portal with the "Missing permissions" warning I had to work through (doc 03, SOAR section). |
| `05-signin-investigation.png` | Investigation query on a test account's sign-ins: three bad-password failures (50126). |
| `06-automation-rule.png` | Automation rule `ar-spray-auto-triage`: on a new password-spray incident, run the playbook, add a tag, assign an owner. |
| `07-playbook-success.png` | A successful playbook run: Sentinel incident trigger, then "Add comment to incident", 1.86 seconds. |
| `08-playbook-run-history.png` | Run history: two failed runs (started by hand, so no incident data) and the successful one started from an incident. |

Everything in these images is explained in the docs; the screenshots are evidence, not the explanation.
