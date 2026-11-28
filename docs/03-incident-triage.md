# 03. Incident response

Sentinel incidents surface in the Microsoft Defender portal (security.microsoft.com) under Incidents. This page is the runbook I follow and the record of each lab incident.

The phases follow the NIST incident handling lifecycle (preparation; detection and analysis; containment, eradication and recovery; post-incident activity), scaled down to a lab.

## Incidents generated so far

| ID | Name | Severity | Category | Created (UTC) | Entities | Source |
|---|---|---|---|---|---|---|
| 2 | Privileged role assigned | High | Privilege Escalation | 2026-11-17 02:56 | 2 accounts | Scheduled detection, Microsoft Sentinel |
| 1 | Password spray: one IP, many accounts | Medium | Credential Access | 2026-11-17 02:47 | 1 IP | Scheduled detection, Microsoft Sentinel |

## Runbook

### 1. Triage (first 15 minutes)

1. Open the incident. Assign it to yourself and set status to **Active / In progress**.
2. Read the alert: which rule fired, which entities (accounts, IPs), what time window.
3. Decide: is this expected activity, a true positive, or a false positive? Write the reason in a comment.

### 2. Investigate

Run the queries below in Sentinel > Logs or Defender > Advanced hunting, replacing the placeholders.

Password spray: what else did the source IP do, and did anything succeed?

```kql
SigninLogs
| where IPAddress == "<source IP>"
| summarize Attempts = count(),
            Accounts = dcount(UserPrincipalName),
            Successes = countif(ResultType == "0"),
            First = min(TimeGenerated), Last = max(TimeGenerated)
    by IPAddress
```

```kql
SigninLogs
| where IPAddress == "<source IP>" and ResultType == "0"
| project TimeGenerated, UserPrincipalName, AppDisplayName, Location
```

Privileged role: what did the account do while it held the role?

```kql
AuditLogs
| where TimeGenerated between (datetime(<assigned>) .. datetime(<removed>))
| where tostring(InitiatedBy.user.userPrincipalName) == "<target account>"
| project TimeGenerated, OperationName, Result, TargetResources
```

### 3. Contain and recover (if it were real)

| Incident | Containment | Recovery |
|---|---|---|
| Password spray, no success | Block the source IP with a Conditional Access named location (exclude break-glass accounts) | Confirm MFA is enforced for all targeted accounts |
| Password spray, with a success | Revoke sessions for the compromised account; force a password reset; block the IP | Review that account's sign-ins and audit activity after the success |
| Unapproved privileged role | Remove the role; revoke the account's sessions | Review every change the account made while privileged; require PIM approval for that role |

In the lab I carry out the actions that are safe and reversible (revoking sessions and forcing password resets for test users), and document the others.

### 4. Close

Set classification and determination, add a closing comment, close. For lab-generated activity: **Benign Positive** (the portal's current name for "true positive, but expected activity"), security testing.

## Incident records

### Incident 1: Password spray

Timeline (UTC). The source IP is my home IPv6 address, shown here as `<home-ipv6>`.

| Time | Event |
|---|---|
| 2026-11-17 01:46 to 02:05 | 18 bad-password failures (50126) against test2, test3, tes4, test5, test6 from `<home-ipv6>`, 3 or 4 each |
| same window | attempts with the right password stopped at forced password change (50055) or MFA enrolment (50072) |
| 2026-11-17 02:47 | rule raised the incident |

What else that IP did, 2026-11-16 18:59 to 2026-11-23 01:58:

| Attempts | Accounts | Bad password | Successes |
|---|---|---|---|
| 84 | 9 | 19 | 50 |

Accounts with a successful sign-in from that IP: only my own account (first success 2026-11-17 02:41) and `admin` (2026-11-17 18:31). None of the five sprayed accounts ever signed in successfully from it.

- **Triage:** One IP, five accounts, about 20 minutes, mostly 50126. Fits a spray pattern.
- **Investigation findings:** No sprayed account was compromised from the source IP. The successes from that IP are the two admin accounts.
- **How I'd read this in production:** an admin account signing in successfully from an IP that sprayed passwords hours earlier is the worst outcome this query can show. I'd treat both admin sessions as compromised until proven otherwise: revoke sessions, reset credentials, review everything those accounts did after 02:41, and block the source.
- **Lab explanation:** the source is my home connection, so the "attacker" and the admin are the same person. Benign.
- **Actions taken:** None needed beyond closing (lab accounts, no compromise). For real accounts: revoke sessions and reset passwords for every targeted account, and confirm MFA registration.
- **Classification:** Benign Positive, security testing. Duplicates closed against this incident.
- **What I would change:** the rule counts accounts per exact IP. My laptop's IPv6 address changes over time (privacy addresses) while the /64 prefix stays the same, so the test users' later successful sign-ins most likely came from other addresses in the same prefix. An attacker on IPv6 could spread a spray the same way. Grouping by /64 prefix closes that gap (doc 02).

Queries used:

```kql
// What did the spraying IP do overall?
SigninLogs
| where TimeGenerated > ago(30d)
| where IPAddress == "<home-ipv6>"
| summarize Attempts = count(), Accounts = dcount(UserPrincipalName),
            BadPassword = countif(ResultType == "50126"),
            Successes = countif(ResultType == "0"),
            First = min(TimeGenerated), Last = max(TimeGenerated)
```

```kql
// Which accounts did it get into?
SigninLogs
| where TimeGenerated > ago(30d)
| where IPAddress == "<home-ipv6>" and ResultType == "0"
| summarize FirstSuccess = min(TimeGenerated) by UserPrincipalName
| order by FirstSuccess asc
```

The first time I ran these, every count was zero. The Advanced hunting time picker was on "Last 24 hours" and the spray was a week old. Putting the time filter in the query fixed it.

### Incident 2 / #28: Privileged role assigned

The original incident was #2. After the rule-lookback problem (doc 02) the same event produced about 20 more; #28 is the one I worked in full, and the rest were closed as duplicates of it.

Timeline (UTC; the Defender portal shows local time, UTC-5):

| Time | Event | Source |
|---|---|---|
| 2026-11-16 18:59 | test1 sign-in failed, bad password (50126) | SigninLogs |
| 2026-11-16 19:00 | test1 self-service password change (forced at first sign-in) | AuditLogs |
| 2026-11-16 19:11 | admin assigned Global Administrator to test1 through PIM (request, then completion) | AuditLogs |
| 2026-11-16 19:34 | test1 sign-in stopped at MFA enrolment (50072) | SigninLogs |
| 2026-11-17 01:32 | test1 sign-in failed, flow token expired (50089) | SigninLogs |
| 2026-11-17 01:32 | admin removed the role; the removal was carried out by MS-PIM | AuditLogs |

- **Triage:** Rule fired on Global Administrator assigned to test1. Assigned the case to myself and set it to in progress.
- **Investigation findings:** test1 held Global Administrator for about 6 h 20 min. It made no directory changes in that window; its only audit event was the password change before the assignment. It never signed in successfully while privileged.
- **Actions taken:** Confirmed the role was removed. For a real account I would also revoke its sessions and review everything it did while privileged.
- **Classification:** Benign Positive (authorised security testing). Closed.
- **Duplicates:** about 20 later incidents for the same event, closed as duplicates of #28 after fixing the rule (doc 02).
- **What I would change:** My first investigation query filtered on `TargetResources[0].userPrincipalName` and missed the assignment event, because in PIM events the first target is the role, not the user. Searching the whole `TargetResources` record fixed it. Same mistake as in my detection rule; I made it twice.

Queries used:

```kql
// Audit trail for test1, from either side
AuditLogs
| where TimeGenerated between (datetime(2026-11-16) .. datetime(2026-11-18))
| where tostring(InitiatedBy) has "test1" or tostring(TargetResources) has "test1"
| project TimeGenerated, OperationName, Result,
          Actor = coalesce(tostring(InitiatedBy.user.userPrincipalName),
                           tostring(InitiatedBy.app.displayName))
| order by TimeGenerated asc
```

```kql
// Did test1 get in while privileged?
SigninLogs
| where TimeGenerated between (datetime(2026-11-16) .. datetime(2026-11-18))
| where UserPrincipalName startswith "test1"
| project TimeGenerated, ResultType, ResultDescription, AppDisplayName
| order by TimeGenerated asc
```

## SOAR: playbook and automation rule

Goal: every new password-spray incident gets a triage comment, a tag and an owner without me touching it.

### Playbook `pb-spray-comment`

Logic App (Consumption) in `rg-sentinel-lab`, Canada Central.

1. Defender portal > Microsoft Sentinel > Configuration > Automation > Create > Playbook with incident trigger. Connection: managed identity.
2. Designer: trigger **Microsoft Sentinel incident**, one action **Add comment to incident (V3)**.
   - Incident ARM id: dynamic content **Incident ARM ID**
   - Message: `Automated triage: <Incident Title>, severity <Incident Severity>. Check whether the source IP had any successful sign-in; revoke sessions for targeted accounts; confirm MFA.`
3. **Publish.** The newer designer keeps edits as a draft; only the published version runs.
4. Logic App > Identity > Azure role assignments: **Microsoft Sentinel Responder** on `rg-sentinel-lab`, so the managed identity can write comments.

Result: run on 2026-11-26 (UTC) succeeded in 1.86 s, comment posted on the spray incident.

### Automation rule `ar-spray-auto-triage`

Trigger: when incident is created. Condition: analytic rule name contains "Password spray". Actions: run `pb-spray-comment`, add tag `auto-triaged`, assign owner. Order 1, no expiry.

End-to-end test, 2026-11-27:

- Negative test first: a spray against only 3 accounts (10 attempts) produced no incident. Correct, the threshold is 5.
- Fresh spray against 6 accounts (12 attempts) from one source.
- Incident #32 activity log, with no manual action from me (times UTC):

| Time | Activity | Performed by |
|---|---|---|
| 22:47 | Case created, alert linked, priority set | Microsoft Defender |
| 22:47 | "Automated triage: Password spray – one IP, many accounts..." comment | pb-spray-comment playbook |
| 22:48 | Tag `auto-triaged` added | Automation rule |
| 22:48 | Assigned to me | Automation rule |

Open question: the spray's events fall in an earlier time bin than the incident creation time. Checking whether the rule's run interval and lookback are really both 1 hour.

Also seen during this test: the Defender playbooks list showed "Missing permissions" with a 401 "token from the wrong issuer" error (a token from Microsoft's tenant instead of mine). It cleared after the UnifiedActions service principal existed and I signed in again; the automated run worked.

### What went wrong getting there

1. **Two failed runs: "Incident Arm id missing" (400).** I started the playbook with Run draft / Run trigger inside the Logic App. A Sentinel-triggered playbook gets its data from the incident; started by hand, the trigger payload is empty, so every incident field was blank. Fix: test only with *Run playbook* from an incident.
2. **The incident ARM ID was also in the comment text** instead of the title. Swapped the chip for Incident Title.
3. **"Grant permissions" failed: "Service principal not found for application ID 58131f34-…".** Looking the ID up from Cloud Shell (`az ad sp create --id <id>`) showed it is **UnifiedActions**, a Microsoft-owned app the Defender portal uses to run actions. My new tenant had never provisioned it. Creating the service principal fixed it. The Sentinel service account (Azure Security Insights) already had Microsoft Sentinel Automation Contributor on the resource group.

### In production I would

- Keep playbooks in source control (export the Logic App JSON) and deploy them with the same pipeline as the analytics rules.
- Use the playbook for enrichment and low-risk actions automatically, and keep disruptive actions (disable account, block IP) behind an approval step or a human.
- Alert on playbook run failures; a silent failing playbook is worse than none.

## Portal behaviour worth knowing

The Cases view opened with a default filter of **Priority score: 15 to 100**. Both lab incidents scored 1 and 2, so the list showed "No incident cases found" until I removed the filter. The rules had worked; the view was hiding the result.
