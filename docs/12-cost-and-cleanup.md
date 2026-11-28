# 12. Cost, schedule and cleanup

The Azure free credit on this subscription runs out on **2026-12-12**. The Sentinel trial on the workspace runs to 2026-12-17, and the Power BI trial a bit longer. The credit date is the one that matters.

## Guardrails

- Subscription stays on the free trial. Never click "Upgrade".
- Cost Management > Budgets: budget of CA$50 on the subscription with alerts at 50% and 90%, so I hear about anything expensive I forgot to delete.
- Workspace daily cap: 1 GB (already set).
- Paid-per-hour network services (Application Gateway WAF, Azure Firewall, DDoS Protection) are not deployed at all; they're documented in doc 10.
- VM: B1s or B2s, auto-shutdown at 23:00, deallocated when not in use.

## Rough schedule

| Days | Work | Doc |
|---|---|---|
| Nov 24-26 | Dashboard polish, close incidents, tune rules (lookback = run interval, alert grouping) | 02, 03 |
| Nov 26-28 | SOAR playbook | 03 |
| Nov 28-Dec 1 | Break-glass, Conditional Access report-only, then on; PIM; RBAC | 08 |
| Dec 1-4 | VNet, NSG, VM, Bastion, flow logs; Defender for Servers, JIT, sample alerts | 09, 10 |
| Dec 6-8 | Screenshots, write-ups, push, LinkedIn post | all |
| Dec 9-11 | Export everything, then tear down | below |

## Teardown checklist (before Dec 12)

1. Export sanitised CSVs: `SigninLogs`, `AuditLogs`, `SecurityIncident`, `SecurityAlert`, and any `NTANetAnalytics` samples.
2. Export the analytics rules (JSON) and the Logic App definition, with IDs replaced.
3. Rebuild the Power BI report from the sanitised CSVs and save it as `identity-signin-dashboard-sample.pbix`.
4. Turn off Defender for Servers on the subscription.
5. Delete the resource groups (`rg-sentinel-lab` and anything created for the network part).
6. Delete the Conditional Access policies in the lab tenant, or leave them in report-only, so a later lab doesn't trip over them.

## Actual spend

Not recorded yet.
