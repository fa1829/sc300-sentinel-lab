# 04. Lessons learned

Things that did not behave the way I assumed. These are the parts I would not have learned from reading alone.

## A correct password is not a successful sign-in

I entered the right password for each test user and expected rows with `ResultType == "0"`. There were none. The sign-ins stopped at interrupts:

| ResultType | Meaning | Where I hit it |
|---|---|---|
| `50126` | Invalid username or password | The deliberate wrong-password attempts |
| `50055` | Password is expired | First sign-in with a temporary password; a change is forced |
| `50072` | User must enrol in MFA | After the password step, before access is granted |
| `50089` | Flow token expired | A sign-in page left open too long |

Consequence for detection: a rule that looks for "failures followed by a success" must decide how to treat these interrupt codes. They are not failures of the password, and they are not successes either.

## PIM changes the shape of audit events

With Privileged Identity Management active, a role assignment is logged as `Add member to role in PIM completed (permanent)`, and the first entry in `TargetResources` is the role, not the user. A query written against the non-PIM event shape returned the event but with an empty target. See [02-detections.md](02-detections.md).

General rule I took from it: select fields in `TargetResources` by their `type`, never by array index.

## Licences gate log export

Audit logs export on the free tier. Sign-in logs need Entra ID P1 or P2. Without the licence the workspace simply has no `SigninLogs` table, which looks like a broken connector.

## Similar product names, different data

"Microsoft Entra ID Protection" and "Microsoft Entra ID" are separate Content hub solutions. The first ingests risk alerts; the second ingests the raw sign-in and audit logs that custom rules query. I installed the wrong one first.

## "Pay-as-you-go" appears in two unrelated places

It is both a subscription type and a Log Analytics pricing tier. Seeing it on the workspace creation screen does not mean the subscription was upgraded.

## A default filter can hide working detections

The Defender portal's Cases view filtered out low-priority incidents by default, so two correctly generated incidents showed as an empty list. When a detection seems not to have fired, query `SecurityAlert` and `SecurityIncident` directly before assuming the rule is broken.

## The portal is moving

Sentinel in the Azure portal is scheduled for retirement on 2027-03-31, after which it is available only in the Defender portal. Rules were created in the Azure portal, and incidents already appear in Defender. New learning should happen in the Defender portal.

## The right tenant matters more than the available credit

My student subscription had credit but sat in a tenant where I have no admin rights. The detections needed a tenant I administer, even though that meant starting a new trial.

## Entra roles and Azure roles are separate systems

Power BI signed in to the Log Analytics API as the tenant's Global Administrator and was still refused ("Access to the resource is forbidden"). Global Administrator is an Entra directory role; the workspace is an Azure resource governed by Azure RBAC. The fix was a **Log Analytics Reader** assignment on the workspace. Details in [05-powerbi-pipeline.md](05-powerbi-pipeline.md).

## Not every non-zero result code is a failure

`50140` is the "Stay signed in?" prompt and `50074` is an MFA challenge. Counting every non-zero `ResultType` as a failure overstates attacks. Interrupts need their own category.

## An exported query can leak identifiers

Log Analytics' "Export to Power BI (M query)" file embeds the workspace ID, and a `.pbix` built on live data embeds real sign-in records. Neither belongs in a public repo; both are excluded in `.gitignore`.

## A dashboard can look plausible and still be wrong

A pie chart of failed sign-ins by outcome showed four equal slices of 33, including "Success". The measure used `CALCULATE(..., SignIns[Outcome] <> "Success")`, and a filter argument on a column **replaces** any filter on that column coming from the visual, so every slice computed the same overall total. Wrapping the condition in `KEEPFILTERS` makes it combine with the visual's filter instead. The slicer was silently affected by the same bug.

Check: a measure filtered to "not Success" must return 0 for the Success slice. Test measures against a case where you know the answer.

## Publishing is not refreshing

A report published from Power BI Desktop carries a snapshot of the data, but not the data-source sign-in. Scheduled refresh in the service stayed disabled ("at least one data source is missing credentials") until OAuth2 credentials were entered on the **semantic model's** settings page, not the workspace settings.

## A rule that re-reads old data creates alert fatigue

The privileged-role rule raised about 20 incidents for a single role assignment, because its lookback window was longer than its run interval. Matching the two and turning on alert grouping fixed it. This is the lab-sized version of the problem every SOC has: a correct rule that produces too much noise gets ignored. Details in [02-detections.md](02-detections.md).

## Searching an audit record by position misses events

Investigating incident #28, my query looked for test1 in `TargetResources[0]` and returned the role removal but not the assignment. In PIM assignment events the first target is the role. Searching `tostring(TargetResources) has "test1"` found both. Actor also came back blank for one removal event because it was performed by the MS-PIM service, not a user, so I added `InitiatedBy.app.displayName` as a fallback. Lesson: when a query returns *some* expected rows, check whether it's silently missing others.

## Defender shows local time, my notes use UTC

Advanced hunting displays timestamps in the browser's time zone (UTC-5 here). My docs and the raw logs use UTC. I now write UTC in every timeline and say so.

## One IPv6 address is not one source

My spray rule treats an IP address as the attacker. My own laptop showed three different IPv6 addresses in one day, all inside the same /64. A per-IP rule can be dodged by rotating addresses; grouping by prefix fixes that but catches more unrelated users behind carrier networks. Details in doc 02.

## The time picker overrides nothing, and everything

Advanced hunting applies its own time range (default "Last 24 hours") unless the query has its own time filter. A week-old spray returned all zeros until I added `where TimeGenerated > ago(30d)`. Now every investigation query states its own window.

## A Sentinel playbook can't be tested from inside the Logic App

Run draft and Run trigger start the workflow with an empty payload, so every incident field is blank and the first Sentinel action fails ("Incident Arm id missing"). Test from an incident with Run playbook.

## A brand-new tenant can be missing Microsoft's own service principals

Granting Sentinel playbook permissions failed with "service principal not found" for an application ID I'd never heard of. `az ad sp create --id <id>` provisioned it and showed what it was (UnifiedActions, used by the Defender portal to run actions). The error message had the answer; I just had to look the ID up instead of retrying the button.

## One trip, four alerts: session "ping-pong"

My impossible-travel test produced four rows for one trip, because two laptops in two countries kept refreshing the same account's tokens. Detecting every change of country turns one event into many alerts. Summarising per user fixed it, and the bouncing itself turned out to be the more interesting signal: two live sessions at once.

## Fixed time bins have edges

Both the spray rule and the first travel rule group events into fixed bins (30 minutes, 1 hour). Anything that straddles a boundary gets split and can fall under the threshold. Comparing each event with the previous one (`prev()`) avoids that for travel; for the spray rule I keep tests inside one bin and note the gap.
