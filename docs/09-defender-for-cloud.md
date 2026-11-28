# 09. Defender for Cloud: posture and workload protection

Status: planned.

> Not started yet. This page is the plan and the steps I will follow; results get added as each part is done.

Two halves:

- **Posture (CSPM).** Foundational CSPM is free and on by default. It gives recommendations, the secure score and the Microsoft cloud security benchmark (MCSB).
- **Workload protection.** Defender for Servers Plan 2. Each Defender plan gets a 30-day free trial when first enabled on the subscription. The trial can't be paused, so I enable it only once the VM from doc 10 exists.

## Part A: Secure score baseline

1. Defender for Cloud > Overview. Record the secure score before changing anything.
2. Recommendations: export the list (Download CSV report) and save a sanitised copy.
3. Regulatory compliance: look at MCSB, and note which controls fail and why.

Baseline secure score: not recorded yet.

## Part B: Fix three recommendations

Pick three that map to the PDF's defence-in-depth layers, for example:

- Identity: "Accounts with owner permissions on Azure resources should be MFA enabled" (Conditional Access in doc 08 should close this).
- Network: "Management ports should be closed on your virtual machines" (fixed with NSG + JIT in doc 10).
- Compute: "Machines should have vulnerability findings resolved" or "System updates should be installed".

For each one, write down: what it flagged, why it matters, what I changed, and whether the score moved. Note that some recommendations take up to 24 hours to re-evaluate.

| Recommendation | Layer | What I changed | Score before / after |
|---|---|---|---|
| Not started | | | |

## Part C: Defender for Servers Plan 2

1. Environment settings > subscription > Defender plans > Servers: On, Plan 2. This starts the 30-day trial.
2. Wait for the VM to show as covered. Check that Defender for Endpoint onboarded.
3. Enable just-in-time VM access on the lab VM (used in doc 10).
4. Generate alerts without attacking anything: Security alerts > **Sample alerts**, pick the subscription and the Servers plan.
5. Connect Defender for Cloud to Sentinel: Content hub > Microsoft Defender for Cloud solution > connector > connect the subscription, with bi-directional sync if offered.
6. Confirm the alerts arrive:

```kql
SecurityAlert
| where TimeGenerated > ago(1d)
| where ProductName in ("Azure Security Center", "Microsoft Defender for Cloud")
| project TimeGenerated, AlertName, AlertSeverity, CompromisedEntity
```

7. Triage one of them in the Defender portal using the runbook in doc 03. Sample alerts are fake, so classify as "Informational, expected activity".

Results: not started.

## Cost note

Defender for Servers Plan 2 is free for 30 days, then billed per server per hour. The credit on this subscription runs out on Dec 12, but I'll still turn the plan off when I tear the lab down so nothing carries over.

## In production I would

- Treat secure score as a trend to report monthly, not a target to game. Some recommendations don't apply and should be exempted with a written reason, not ignored.
- Assign each recommendation an owner and a due date (governance rules in Defender CSPM do this).
- Route high-severity Defender alerts into the same incident queue as Sentinel detections, which the connector does.

## Mistakes and notes

None yet.
