# 02. Detections

All three are Sentinel **scheduled query rules**. The KQL for each is in [../detections/](../detections/).

Common settings while testing:

| Setting | Lab value | What I would use in production |
|---|---|---|
| Run query every | 1 hour | 1 hour or less |
| Lookup data from the last | 1 day | Same as the run interval, to avoid repeat alerts |
| Alert threshold | Greater than 0 results | Same |

The 1-day lookup is deliberate: it let a newly created rule catch test events that were already an hour old. The cost is that the same events can alert again on each hourly run for a day.

---

## 1. Password spray: one IP, many accounts

File: [password-spray.kql](../detections/password-spray.kql)

**Idea.** A spray tries one or two passwords against many accounts, staying under the per-account lockout threshold. Per-account failure counts miss it. Counting distinct accounts per source IP does not.

**Logic.** Bad-password failures (`ResultType == "50126"`), grouped by IP in 30-minute bins, alerting when 5 or more distinct accounts are targeted.

**Test.** One IP failed against `test2`, `test3`, `tes4`, `test5` and `test6` between 01:46 and 01:57 UTC on 2026-11-17. Five accounts in one 30-minute bin, so the rule fired.

**Entity mapping.** IP > Address > `IPAddress`.

**Known weaknesses.**

- An attacker who rotates source IPs (the common case in real sprays) stays under the per-IP threshold. A stronger version would also count failures across all IPs per time window, or group by ASN or user agent.
- A shared corporate egress IP or NAT gateway with several users mistyping passwords can trigger it. I have no real traffic to measure how often.
- Fixed 30-minute bins can split one spray across two bins and miss it. A sliding window would fix that.
- The threshold of 5 is sized to a six-user lab.

---

## 2. Privileged role assigned

File: [privileged-role-assigned.kql](../detections/privileged-role-assigned.kql)

**Idea.** Adding an account to a high-privilege role is a standard persistence and escalation step, and it should be rare enough to review every time.

**Logic.** Audit events for a completed role addition, with the role and the target user pulled out of `TargetResources`, filtered to a short list of high-privilege roles.

**Test.** `test1` was assigned Global Administrator at 19:11 UTC on 2026-11-16 and removed at 01:32 UTC on 2026-11-17. The rule fired on the assignment.

**Entity mapping.** Account > FullName > `Target`, and Account > FullName > `Actor`.

**What I got wrong first.** My first version filtered on `OperationName == "Add member to role"` and read the user from `TargetResources[0]`. With PIM active in the tenant:

- the operation is named `Add member to role in PIM completed (permanent)`
- `TargetResources[0]` is the role, not the user
- the removal reads `Remove member from role ...`, which a filter on "member to role" does not match

The fix was to match on substrings and to select the role and user by their `type` field with `mv-apply`, not by array position.

**Known weaknesses.**

- The role list is hard-coded and short. Microsoft marks many more roles as privileged.
- It covers active assignments. Eligible (just-in-time) PIM assignments and role-assignable group membership changes are separate events that this rule does not look at.
- In an organisation with routine admin onboarding, this needs an allow-list of expected actors or a change-ticket check, or it becomes noise.

---

## 3. Impossible travel

File: [impossible-travel.kql](../detections/impossible-travel.kql)

**Status: deployed 2026-11-28. Query tested against a VPN sign-in.** The incident from the first scheduled run isn't written up here yet.

**Idea.** The same account signing in successfully from two countries within an hour is unlikely to be one person.

**Test.** test2 signed in from my laptop at home (Canada), then from a second laptop on a VPN exiting in the Netherlands, about a minute later. Both sessions stayed open.

**What the first query showed.** Four rows for one trip: CA→NL, NL→CA, CA→NL, NL→CA, 1 to 5 minutes apart, between 04:28 and 04:44 UTC. Both laptops kept refreshing tokens and opening apps, and every refresh is a new successful sign-in, so the account bounced between countries. As a rule that would be four alerts for one event.

That "ping-pong" is a stronger signal than the single hop: it means **live sessions in two countries at the same time**, which in a real tenant usually points to a stolen session token or shared credentials.

**Logic, version 2.**
- Compare each successful sign-in with the same user's previous one (`prev()` after sorting), instead of fixed 1-hour bins. Version 1 would have missed a trip at 09:55 and 10:05.
- Keep changes of country within 60 minutes.
- Summarise per user: first and last time, number of country changes, the hops, fastest change, one IP for the entity.

Result on the test data: one row for test2, CountryChanges 4, Hops CA→NL and NL→CA, fastest 1 minute.

**Schedule.** Run every hour, look back 2 hours, so a trip that straddles two runs is still seen. The cost is that each trip is seen twice; alert grouping (entities match, 24 h) is meant to merge that into one incident. Screenshot 02 shows grouping still off right after I created the rule, which is exactly the setting that has to be switched on before the second run.

**Known weaknesses.**
- Country names, not distance and speed. Montreal to Toronto in an hour is fine and stays silent; two countries a short train ride apart would alert.
- VPNs, mobile carriers and cloud proxies are the classic false positive, as my own test shows. A real deployment would exclude known corporate VPN egress IPs.
- Entra ID Protection has its own travel detection based on learned behaviour. I haven't compared its result with this rule yet.

---

## Tuning: one event, 20 incidents

On 2026-11-21 the Defender portal showed incident #28, "Privileged role assigned", created that day for a role assignment made on 2026-11-16, with 20 similar cases listed.

Cause: the rule ran every hour but looked back further than one hour. Every run found the same audit event again and raised a new alert, and each alert became its own incident. I had set the long lookback on purpose so a brand-new rule would catch test events from earlier in the day, and then forgot to set it back.

Fix, on both rules:

1. Run every 1 hour, look back 1 hour, so each event is seen by exactly one run.
2. Incident settings > Alert grouping: on, group when all entities match, 24-hour window. If the same thing happens again, it adds an alert to the existing incident instead of opening a new one.
3. Closed the duplicates in bulk as "Informational, expected activity", comment "Duplicate of #28, caused by rule lookback window".

Result after the change: the end-to-end spray test on 2026-11-27 (doc 03) produced one incident, not a stream of them. I haven't watched it over a longer period.

Trade-off: a 1-hour lookback can miss events that arrive late. Sign-in logs can take several minutes to land in the workspace, so in production I'd look back slightly further than the run interval (say 1 h 10 min) and rely on alert grouping to absorb the small overlap.


---

## Weakness found: IPv6 address rotation

While investigating the spray (doc 03) I ran `ipconfig` on my laptop. It had three IPv6 addresses that day, none of them the one that sprayed a week earlier, but all with the same first four groups: the household's /64 prefix. Windows rotates the second half (privacy addresses).

The spray rule counts distinct accounts per exact `IPAddress`. An attacker on IPv6 who rotates addresses inside one /64 could spread the attempts and stay under the threshold. The query below groups by prefix instead. It's in [password-spray.kql](../detections/password-spray.kql) as a second version.

```kql
SigninLogs
| where ResultType == "50126"
| extend Source = iff(IPAddress contains ":", parse_ipv6_mask(IPAddress, 64), IPAddress)
| summarize TargetedUsers = dcount(UserPrincipalName),
            Attempts      = count(),
            DistinctIPs   = dcount(IPAddress),
            Users         = make_set(UserPrincipalName, 20)
    by Source, bin(TimeGenerated, 30m)
| where TargetedUsers >= 5
```

Trade-off: a /64 is usually one household or one small office, but a mobile carrier or a large NAT can put many unrelated users behind one prefix, so false positives go up. In production I'd run both versions for a while and compare what each catches.

Not deployed as a rule yet. During testing my own household showed up as two different IPv6 addresses in the same /64 plus one IPv4 address, which is the problem in miniature.

Another data point: a spray on 2026-11-26 came from my home **IPv4** address, while the earlier ones came from IPv6. Same laptop, same network, the browser just picked a different protocol. Two different source values for one household, before rotation even comes into it.
