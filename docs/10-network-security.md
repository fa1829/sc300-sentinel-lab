# 10. Network security: VNet, NSG, Bastion, JIT, flow logs, WAF

Status: planned. Paid-per-hour network services (WAF, Azure Firewall, DDoS Protection) are designed here but not deployed.

> Not started yet. This page is the plan and the steps I will follow; results get added as each part is done.

The goal is a small network I can explain layer by layer: no public management ports, deny by default, every flow logged into the same workspace as everything else.

## Design

```
vnet-lab  10.10.0.0/16  (Canada Central)
  snet-app   10.10.1.0/24   vm-lab01 (Ubuntu, B1s/B2s, no public IP)
  snet-agw   10.10.2.0/24   reserved for Application Gateway WAF_v2 (not deployed)

nsg-app on snet-app:
  inbound  allow 80   from snet-agw only
  inbound  deny  all  (default rules, plus an explicit deny for clarity)
  no inbound 22 or 3389 from the internet
```

## Part A: VNet, subnet, NSG, VM

1. Create `vnet-lab` and `snet-app` in `rg-sentinel-lab`.
2. Create `vm-lab01` with **no public IP** and the NIC in `snet-app`.
3. Create `nsg-app` and associate it with `snet-app`.
4. Effective security rules on the NIC: confirm nothing is open to the internet.

## Part B: Get in without opening port 22

Bastion Developer is free, connects to one VM at a time, and is available in Canada Central. VM > Connect > Bastion deploys it automatically.

Test: connect through Bastion, then confirm that SSH to the VM from my laptop fails (there's no public IP).

Result: not started.

## Part C: Just-in-time access (needs Defender for Servers Plan 2, doc 09)

1. Defender for Cloud > Workload protections > Just-in-time VM access > enable on `vm-lab01` for port 22, max 1 hour, my IP only.
2. Request access, check that the NSG gains a temporary allow rule, wait for it to expire, check that the rule is gone.
3. JIT requests show up in the activity log:

```kql
AzureActivity
| where OperationNameValue has "JITNETWORKACCESSPOLICIES/INITIATE"
| project TimeGenerated, Caller, ResourceGroup, ActivityStatusValue
```

(Needs the Azure Activity connector in Sentinel. Connect the subscription first.)

Result: not started.

## Part D: Flow logs and traffic analytics

1. Network Watcher > Flow logs > Create > target `vnet-lab`, a storage account in the same region, enable **Traffic analytics** with workspace `law-sentinel-lab`, 10-minute interval.
2. Generate some traffic: curl from the VM to the internet, plus a few blocked attempts.
3. Query it (traffic analytics can take up to an hour to show up):

```kql
NTANetAnalytics
| where TimeGenerated > ago(1d) and SubType == "FlowLog"
| summarize Flows = count() by FlowStatus, FlowType, DestPort
| order by Flows desc
```

4. Detection: who changed NSG rules.

```kql
AzureActivity
| where OperationNameValue =~ "MICROSOFT.NETWORK/NETWORKSECURITYGROUPS/SECURITYRULES/WRITE"
| where ActivityStatusValue == "Success"
| project TimeGenerated, Caller, ResourceGroup, Resource = tostring(Properties_d.resource)
```

(I haven't tested whether `Properties_d.resource` is the right path; adjust after looking at a real row.)

Results: not started.

## Part E: WAF in front of a web page (designed, not deployed: cost)

I decided not to deploy this. The steps below are how I would test it.

Application Gateway WAF_v2 bills per gateway-hour plus capacity units. Microsoft's pricing doc lists the fixed part at US$0.443/hour, so a few hours is affordable but a forgotten gateway isn't.

1. Install nginx on `vm-lab01` (`sudo apt install nginx`).
2. Create an Application Gateway, tier WAF V2, in `snet-agw`, backend `vm-lab01:80`, WAF policy in **Detection** mode first, OWASP managed rules.
3. Diagnostic setting on the gateway: firewall logs to `law-sentinel-lab`, resource-specific tables.
4. Send a few obviously malicious test requests from my laptop, e.g. `curl "http://<agw-ip>/?id=1%27%20OR%201=1--"` and `curl "http://<agw-ip>/?q=<script>alert(1)</script>"`.
5. Check the logs, switch the policy to **Prevention**, repeat, confirm a 403.

```kql
AGWFirewallLogs
| where TimeGenerated > ago(1d)
| summarize Hits = count() by RuleId, Message, Action
| order by Hits desc
```

(If the diagnostic setting used Azure diagnostics mode instead, the table is `AzureDiagnostics` with `Category == "ApplicationGatewayFirewallLog"`.)

6. Delete the Application Gateway the same day.

## What I'm not deploying, and why

- **Application Gateway WAF.** Billed per hour plus capacity units. Designed above, not deployed.
- **Azure Firewall.** A central egress firewall is the right design for hub-and-spoke, but it bills per deployment hour and even the Basic SKU adds up. Not deployed.
- **DDoS Protection.** IP Protection is US$199/month per protected public IP. Not worth it for a lab with no public service. Basic infrastructure-level DDoS protection is on for every Azure public IP anyway, and I can explain the difference between that and the paid tiers.

## In production I would

- Use hub-and-spoke: Azure Firewall in the hub for egress filtering, WAF in front of every internet-facing app, NSGs on every subnet.
- Use Bastion Standard or Premium (session recording, peering) rather than Developer, and remove public IPs from VMs by policy (Azure Policy deny).
- Turn on flow logs for every VNet and send them to the SIEM, with retention set by the logging policy.

## Mistakes and notes

None yet.
