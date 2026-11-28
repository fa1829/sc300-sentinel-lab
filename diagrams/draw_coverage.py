# Defence-in-depth coverage map for the lab. Re-run after updating STATUS.
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

DONE, PLAN, DOC = "#1a7f37", "#bf8700", "#8c959f"
LAYERS = [
    ("Identity & access", [("Users and roles", DONE), ("PIM role events", DONE), ("Entra roles vs RBAC", DONE),
                           ("Conditional Access + MFA", PLAN), ("PIM just-in-time", PLAN), ("Custom RBAC role", PLAN)]),
    ("Perimeter & network", [("VNet + NSG", PLAN), ("Bastion (no public IP)", PLAN), ("JIT VM access", PLAN),
                             ("Flow logs", PLAN), ("WAF_v2", DOC), ("Firewall / DDoS", DOC)]),
    ("Compute", [("Defender for Servers P2", PLAN), ("Vulnerability findings", PLAN), ("Sample alerts", PLAN)]),
    ("Detection & response", [("Sentinel + Entra logs", DONE), ("KQL rules", DONE), ("Rule tuning", PLAN),
                              ("Incident runbook", DONE), ("Logic Apps playbook", DONE)]),
    ("Posture & governance", [("Secure score baseline", PLAN), ("MCSB compliance", PLAN), ("Law 25 / PIPEDA mapping", DONE)]),
    ("Reporting", [("Power BI from Log Analytics", DONE), ("Published + refresh", DONE), ("Incidents page", PLAN)]),
]

fig, ax = plt.subplots(figsize=(16, 9), dpi=100)
ax.set_xlim(0, 16); ax.set_ylim(0, 9); ax.axis("off")
ax.text(0.4, 8.45, "Lab coverage by layer", fontsize=24, fontweight="bold", color="#1b1f24")
ax.text(0.4, 8.0, "Shared responsibility: Microsoft runs the datacentre and host; these layers are mine to configure.",
        fontsize=12.5, color="#57606a")
y = 7.25
for name, items in LAYERS:
    ax.add_patch(FancyBboxPatch((0.4, y - 0.45), 15.2, 0.9, boxstyle="round,pad=0,rounding_size=0.12",
                                facecolor="#f6f8fa", edgecolor="#d0d7de", lw=1))
    ax.text(0.65, y, name, fontsize=13, fontweight="bold", color="#1b1f24", va="center")
    x = 3.35
    for label, c in items:
        w = 0.084 * len(label) + 0.38
        ax.add_patch(FancyBboxPatch((x, y - 0.24), w, 0.48, boxstyle="round,pad=0,rounding_size=0.22",
                                    facecolor=c + "22", edgecolor=c, lw=1.3))
        ax.text(x + w / 2, y, label, fontsize=9.8, color="#1b1f24", ha="center", va="center")
        x += w + 0.12
    y -= 1.1
lx = 0.4
for lab, c in [("done", DONE), ("planned before Dec 12", PLAN), ("documented, not deployed (cost)", DOC)]:
    ax.add_patch(FancyBboxPatch((lx, 0.25), 0.35, 0.3, boxstyle="round,pad=0,rounding_size=0.1", facecolor=c + "22", edgecolor=c))
    ax.text(lx + 0.5, 0.4, lab, fontsize=11, color="#57606a", va="center")
    lx += 0.9 + 0.11 * len(lab)
fig.savefig("coverage.png", bbox_inches="tight", pad_inches=0.25, facecolor="white")
