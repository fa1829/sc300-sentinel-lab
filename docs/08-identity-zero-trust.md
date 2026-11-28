# 08. Identity and Zero Trust: Conditional Access, MFA, PIM, RBAC

Status: planned. Results sections get filled in as I do each part.

> Not started yet. This page is the plan and the steps I will follow; results get added as each part is done.

Licence: Entra ID P2 trial (Conditional Access needs P1, PIM and access reviews need P2).

Zero Trust in one line, the way I understand it: don't trust a sign-in because it came from inside the network or because the password was right. Check the user, the device and the risk every time, give the minimum access, and assume something is already compromised.

## Part A: Break-glass account first

Before touching Conditional Access, create an emergency access account so a bad policy can't lock me out of my own tenant.

Steps:
1. Entra > Users > New user: `bg-admin01@<tenant>.onmicrosoft.com`. Cloud-only, long random password stored offline.
2. Assign Global Administrator (permanent, active). This is the one exception to "no standing admin access".
3. Exclude it from every Conditional Access policy below.
4. Detection: alert on any sign-in by this account. It should never sign in unless something is broken.

```kql
SigninLogs
| where UserPrincipalName startswith "bg-admin"
| project TimeGenerated, UserPrincipalName, ResultType, IPAddress, AppDisplayName
```

Result: not started.

## Part B: Conditional Access, report-only before enforcing

Policies, all named with a `LAB-` prefix:

| Policy | Users | Condition | Control |
|---|---|---|---|
| LAB-01 Require MFA for admins | Directory roles: Global Admin, Privileged Role Admin, Security Admin | All cloud apps | Require MFA |
| LAB-02 Block legacy authentication | All users except break-glass | Client apps: Exchange ActiveSync, Other clients | Block |
| LAB-03 Require MFA for all users | All users except break-glass | All cloud apps | Require MFA |

Steps:
1. Entra > Protection > Conditional Access > New policy. Create all three in **Report-only**.
2. Sign in as test users and as admin for a day.
3. Check what each policy *would* have done:

```kql
SigninLogs
| where TimeGenerated > ago(1d)
| mv-expand CAP = ConditionalAccessPolicies
| extend Policy = tostring(CAP.displayName), Result = tostring(CAP.result)
| where Policy startswith "LAB-"
| summarize SignIns = count() by Policy, Result
| order by Policy, Result
```

`reportOnlyFailure` and `reportOnlyInterrupted` are the sign-ins that would have been blocked or challenged.

4. Turn LAB-01 and LAB-02 **On**. Leave LAB-03 in report-only for a day, then switch it on.
5. Test: sign in as a test user without MFA registered and confirm the prompt. Try a legacy protocol if I can find a client that still uses one (not essential).

Detection: someone changing Conditional Access is worth knowing about.

```kql
AuditLogs
| where OperationName in ("Add conditional access policy",
                          "Update conditional access policy",
                          "Delete conditional access policy")
| extend Actor = tostring(InitiatedBy.user.userPrincipalName),
         Policy = tostring(TargetResources[0].displayName)
| project TimeGenerated, OperationName, Actor, Policy
```

Results:
- Report-only findings: not started
- Anything that surprised me: not started

## Part C: PIM, moving from standing access to just-in-time

Right now `admin` has Global Administrator all the time. That's the thing PIM is supposed to fix.

Steps:
1. Entra > Identity Governance > Privileged Identity Management > Microsoft Entra roles > Settings > Security Administrator:
   - Activation maximum duration: 2 hours
   - Require MFA on activation, require justification
   - Require approval, approver: `admin`
2. Assignments > Add > `test2` as **Eligible** for Security Administrator.
3. Sign in as `test2`, go to My roles, activate, give a justification.
4. As `admin`, approve the request.
5. Confirm it expires after 2 hours.
6. Access review: Identity Governance > Access reviews > New, scope Security Administrator, reviewer `admin`, one-time. Complete it and deny `test2`.

KQL to find activations:

```kql
AuditLogs
| where OperationName has "PIM activation"
| extend Actor = tostring(InitiatedBy.user.userPrincipalName)
| project TimeGenerated, OperationName, Actor, Result
```

(Check the exact operation names in the results. PIM writes "requested", "approved" and "completed" events separately.)

Results: not started.

## Part D: Azure RBAC with least privilege

I already hit this once: Global Administrator gave no access to the Log Analytics workspace (doc 05). This part makes the RBAC side deliberate.

Steps:
1. Give `test3` **Reader** on `rg-sentinel-lab` only. Sign in as test3, confirm they can see resources but not change them, and can't see anything outside the resource group.
2. Create a custom role "Lab VM Operator" that can start, stop and restart VMs but not create or delete them:
   - `Microsoft.Compute/virtualMachines/read`
   - `Microsoft.Compute/virtualMachines/start/action`
   - `Microsoft.Compute/virtualMachines/powerOff/action`
   - `Microsoft.Compute/virtualMachines/restart/action`
   - `Microsoft.Compute/virtualMachines/deallocate/action`
3. Assign it to `test4` at the VM scope (after doc 10's VM exists). Test that delete fails.

Results: not started.

## In production I would

- Run every Conditional Access policy in report-only for at least a week, and check the report against the list of service accounts and apps before enforcing.
- Keep two break-glass accounts, using FIDO2 keys rather than passwords, stored separately, with sign-in alerts going to more than one person.
- Use PIM for every privileged role, not just one, with regular access reviews.
- Prefer built-in RBAC roles where they fit. Custom roles need an owner and a review, or they drift.

## Mistakes and notes

None yet.
