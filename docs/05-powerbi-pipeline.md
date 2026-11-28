# 05. Sentinel to Power BI pipeline

Goal: a sign-in monitoring dashboard in Power BI, fed directly from the Log Analytics workspace behind Microsoft Sentinel.

Status: connection working, report published to the Power BI service (Fabric trial), refresh from the service working. Incidents page still to do.

## How it works

```
KQL query in Sentinel > Logs
   |  Export > Export to Power BI (as an M query)
   v
PowerBIQuery.txt   (Power Query M script that calls the Log Analytics query API)
   |  Power BI Desktop > Get data > Blank query > Advanced Editor > paste
   v
SignIns table in Power BI  ->  DAX measures  ->  report page
```

The exported file is not data. It is a script that runs the KQL against the Log Analytics API each time the report refreshes. It contains the workspace ID, so **it is excluded from this repo** (see `.gitignore`).

## Source query

```kql
SigninLogs
| where TimeGenerated > ago(30d)
| extend Country = tostring(LocationDetails.countryOrRegion),
         Outcome = case(ResultType == "0", "Success",
                        ResultType == "50126", "Bad password",
                        ResultType in ("50055","50072","50140"), "Interrupted (password change / MFA / KMSI)",
                        "Other failure")
| project TimeGenerated, UserPrincipalName, ResultType, Outcome, IPAddress, Country, AppDisplayName
```

Grouping result codes into a readable `Outcome` column in KQL, before Power BI sees the data, kept the report simple. Raw codes such as `50055` mean nothing to someone reading a dashboard.

## Accounts and permissions

| Need | Account | Why |
|---|---|---|
| Power BI Desktop (build) | None | Desktop works without signing in |
| Data source credential for the API | Lab tenant work account, as **Organizational account** | Must be able to read the workspace |
| Power BI service (publish) | Lab tenant work account | Consumer addresses (outlook.com, gmail.com) cannot sign up for the Power BI service |

## What broke, and the fix

### "Expression.Error: Access to the resource is forbidden"

The data source sign-in succeeded with the tenant's Global Administrator account, and the query was still refused.

**Cause.** Global Administrator is an **Entra ID role**: it controls the directory (users, groups, licences, directory roles). The Log Analytics workspace is an **Azure resource**, governed by **Azure RBAC**, a separate permission system. The workspace's subscription had been created by a different account, so the Global Administrator had no Azure role on it at all.

**Fix.**

1. Workspace > Access control (IAM) > Add role assignment.
2. Role: **Log Analytics Reader** (read-only; least privilege for a reporting connection).
3. Member: the account Power BI signs in with.
4. In Power BI: File > Options and settings > Data source settings > select the Log Analytics source > Clear Permissions, then refresh and sign in again.

This is the most useful thing the Power BI work taught me, and it is directly SC-300 material: Entra roles and Azure roles are assigned, scoped and audited separately.

### Date/time type

The API returns `TimeGenerated` as date/time with time zone. Changing it to plain **Date/Time** in Power Query made it usable for the hourly `Hour` column. Values remain in UTC.

### Report building mistakes

- Working in **focus mode** (the "Back to report" view) meant every change went to the same visual, so one chart kept being overwritten.
- Selecting a chart type while a visual is selected **changes** that visual instead of adding a new one. Click an empty part of the canvas first.
- Stacking unrelated measures (a percentage on top of counts) in one column chart produced a misleading picture. One stack should be parts of one whole.

## Publishing and refresh

1. Started the 60-day Power BI / Fabric trial as the lab tenant work account.
2. Power BI Desktop: signed in with the same account, then Publish > My workspace.
3. The service then refused scheduled refresh: *"at least one data source is missing credentials"*. The Desktop sign-in does not travel with the file.
4. Fix: My workspace > the **semantic model** (not the report) > Settings > Data source credentials > Edit credentials > OAuth2, privacy level Organizational > sign in. Then Refresh > daily schedule on.
5. Verified with Refresh now and Refresh history; the report then showed sign-ins from later dates.

## Still to do

- Finish the page layout and colour series by meaning (success green, bad password red, interrupted amber, other grey).
- Rebuild a shareable copy of the report from `sample-data/signin-sample.csv` so the `.pbix` file can be committed without live tenant data.

Report details (measures and layout): [../powerbi/README.md](../powerbi/README.md).

---

## Second pipeline: Sentinel incidents to Power BI

Status: to do. Close the lab incidents first (see [03-incident-triage.md](03-incident-triage.md)); otherwise status and time-to-close have nothing to show.

### Why

The sign-in page shows raw activity. An incident page shows the SOC side: how many incidents, how severe, how many are still open, and how long they take to close. That is the reporting a security manager actually asks for.

### Source query

Sentinel writes a new row to `SecurityIncident` every time an incident changes (created, assigned, closed). `arg_max` keeps only the latest row per incident.

```kql
SecurityIncident
| where TimeGenerated > ago(30d)
| summarize arg_max(TimeGenerated, *) by IncidentNumber
| extend Owner        = tostring(Owner.assignedTo),
         Tactics      = strcat_array(AdditionalData.tactics, ", "),
         AlertCount   = toint(AdditionalData.alertsCount),
         HoursToClose = iff(isnotempty(ClosedTime),
                            datetime_diff('minute', ClosedTime, CreatedTime) / 60.0,
                            real(null))
| project IncidentNumber, Title, Severity, Status, Classification, Owner,
          Tactics, AlertCount, CreatedTime, ClosedTime, HoursToClose
```

If `Tactics` or `AlertCount` errors or comes back empty, check the field names under `AdditionalData` in one result row and adjust; drop them if needed.

### Steps

1. Run the query in Sentinel > Logs and confirm one row per incident.
2. Export > Export to Power BI (as an M query).
3. In Power BI Desktop: Home > Transform data. In Power Query, New Source > Blank query > Advanced Editor, paste, Done. The existing Log Analytics credential is reused.
4. Change `CreatedTime` and `ClosedTime` to Date/Time. Rename the query `Incidents`. Close & Apply.
5. Add the incident measures from [../powerbi/measures.dax](../powerbi/measures.dax).
6. Add a second report page named **Incidents** (layout in [../powerbi/README.md](../powerbi/README.md)).

`Owner` contains an email address. Blur it in screenshots.
