"""Build the instructor's current-rule inventory and proposed design worksheet."""

import csv
import json
import sys
from itertools import combinations
from pathlib import Path
from statistics import mean

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as letter

from app.transformation import competition, portfolio, strategic_alignment
from app.transformation import family_priorities as policy
from scripts.w14_diagnostics import opening

docs = Path(__file__).resolve().parents[2] / "docs"
book = Workbook()
book.remove(book.active)
pack = json.loads(opening(True, True, True, True, True))[0]
options = pack["options"]
products = portfolio.MODULES
strategies = pack["strategies"]
objectives = pack["objectives"]
assert products.keys() == policy.FAMILY.keys() == options.keys()


def name(k):
    return {"onprem": "On-premises server", "hybrid_plat": "Hybrid hosting"}.get(
        k, options[k]["name"]
    )


def obj(keys):
    return " + ".join(objectives[k]["name"] for k in keys)


def fill(c):
    return PatternFill("solid", fgColor=c)


def sheet(title, heading, note, headers, widths, rows, freeze="B5", height=32):
    ws = book.create_sheet(title)
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 85
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.print_title_rows = "1:4"
    ws.sheet_properties.tabColor = "08786F" if title != "Proposed rules" else "C45A16"
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[letter(i)].width = w
    for n, value in [(1, heading), (2, note)]:
        ws.merge_cells(start_row=n, end_row=n, start_column=1, end_column=len(headers))
        c = ws.cell(n, 1, value)
        c.font = Font(
            name="Calibri",
            bold=True,
            size=16 if n == 1 else 11,
            color="FFFFFF" if n == 1 else "15465D",
        )
        c.fill = fill("12324A" if n == 1 else "DEEEF4")
        c.alignment = Alignment(vertical="center", indent=1, wrap_text=True)
        ws.row_dimensions[n].height = 34
    ws.row_dimensions[3].height = 6
    for i, row in enumerate([headers, *rows], 4):
        assert len(row) == len(headers) == len(widths)
        ws.row_dimensions[i].height = 35 if i == 4 else height
        for j, v in enumerate(row, 1):
            c = ws.cell(i, j, v)
            c.font = Font(
                name="Calibri",
                bold=i == 4 or j == 1,
                size=11,
                color="FFFFFF" if i == 4 else "193A4E",
            )
            c.fill = fill(
                "08786F"
                if i == 4
                else {
                    "Mismatch": "FDE3D8",
                    "Primary": "CCF1DE",
                    "Shared": "DEEEF4",
                    "Locked": "FFE3BD",
                }.get(v, "F0F6F9" if i % 2 else "FFFFFF")
            )
            c.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
            if isinstance(v, float):
                c.number_format = "0.0000"
    ws.freeze_panes = freeze
    ws.auto_filter.ref = f"A4:{letter(len(headers))}{ws.max_row}"
    return ws


def host_link(k):
    if k in portfolio.HOSTS:
        return "Host component"
    if k in portfolio.DATABASES or k == "custom_erp":
        return "Direct assignment"
    if k in portfolio.ERP:
        return "Vendor managed"
    if k in ("salesforce", "hubspot"):
        return "Indirect via order and inventory dispatch"
    if k in ("siemens_mes", "scm_suite", "ai_vision"):
        return "Indirect via inventory"
    if k in ("supplier_exchange", "ai_invoice"):
        return "Indirect via payables"
    return "No direct assignment"


def build():
    sheet(
        "Guide",
        "MIS-Sim   /   Strategy and technology review",
        "W14N   •   Current W14M engine unless explicitly marked proposed. All numbers are simulation values.",
        ["Question", "Worksheet", "How to read it"],
        [34, 28, 90],
        [
            [
                "Where did the points go?",
                "Index trace",
                "Contribution in cumulative index points for each KPI. Compare an investment with the same strategy’s ERP baseline.",
            ],
            [
                "Did hosting matter?",
                "Host replays",
                "Mean of six firms. Only the final three rounds use the new workload. Zero and 100 are security settings.",
            ],
            [
                "Which choices exist?",
                "Catalogue",
                "Each product has a family, technical dependencies and a route to company records. Infrastructure is broader than the three assignable hosts.",
            ],
            [
                "What matches?",
                "Family roles",
                "Family-level rules for each strategy. An objective can block purchase or limit strategic use even within a primary family.",
            ],
            [
                "Which combinations work?",
                "Strategy and objectives",
                "Filter by strategy, objectives and application. All 14 permitted nonempty objective sets appear for each strategy. Check prerequisites separately.",
            ],
            [
                "What can I configure?",
                "Options and tiers",
                "All add-on associations and four tiers. Add-ons scale continuously within the allowed range. Costs are in millions.",
            ],
            [
                "Which host can I assign?",
                "Host links",
                "All three hosts crossed with every other product. Only direct assignments are selectable by the student.",
            ],
            [
                "What should change?",
                "Proposed rules",
                "Suggested causal rules for discussion. No new rules or scores have been activated.",
            ],
        ],
        height=44,
    )
    with open(sys.argv[1]) as f:
        data = list(csv.DictReader(f))
    assert len(data) == 600

    def avg(stack, st, k):
        a = [float(r[k]) for r in data if r["stack"] == stack and r["strategy"] == st]
        assert len(a) == 60
        return mean(a)

    rows = []
    for k in [*pack["kpis"], "total"]:
        spec = pack["kpis"].get(k, {})
        key = "points_" + k if k != "total" else "score"
        cells = []
        for st in ("cost_leadership", "customer_supplier_intimacy"):
            base = avg("core", st, key)
            cells.extend([base, avg("mes", st, key) - base, avg("crm", st, key) - base])
        rows.append(
            [
                spec.get("name", "Total"),
                spec.get("perspective", "All"),
                spec.get("weight", 1) * 25 if k != "total" else 100,
                *cells,
            ]
        )
    for col in range(3, 9):
        assert abs(sum(x[col] for x in rows[:-1]) - rows[-1][col]) < 1e-7
    sheet(
        "Index trace",
        "01   /   Where the score changes",
        "W14M ten-round average across six firms. CL means cost leadership. CI means customer and supplier intimacy. Deltas are points above the matching core.",
        [
            "Measure",
            "Perspective",
            "Max points",
            "CL core",
            "CL MES Δ",
            "CL CRM Δ",
            "CI core",
            "CI MES Δ",
            "CI CRM Δ",
        ],
        [38, 20, 14, 14, 14, 14, 14, 14, 14],
        rows,
    )
    with open(sys.argv[2]) as f:
        hosts = list(csv.DictReader(f))
    assert len(hosts) == 288
    grouped = {}
    for r in hosts:
        key = tuple(
            r[k]
            for k in ("strategy", "objective", "application", "host", "security_pct")
        )
        grouped.setdefault(key, []).append(r)
    rows = []
    for (s, o, a, h, security), group in grouped.items():
        assert len(set(x["firm"] for x in group)) == 6
        rows.append(
            [
                strategies[s]["name"],
                obj([o]),
                name(a),
                name(h),
                int(security),
                *[
                    mean(float(x[k]) for x in group)
                    for k in (
                        "index",
                        "net_M",
                        "uptime",
                        "offline",
                        "dispatch_interruptions",
                    )
                ],
            ]
        )
    assert len(rows) == 48
    sheet(
        "Host replays",
        "02   /   Matched hosting tests",
        "Index and net income cover R1–10. Uptime, host outages and dispatch interruptions cover R8–10. The host runs custom ERP. CRM and MES have no direct selector.",
        [
            "Strategy",
            "Objective",
            "Application",
            "ERP host",
            "Security %",
            "Index",
            "Net $M",
            "Uptime (0–1)",
            "Offline rounds",
            "Dispatch issues",
        ],
        [31, 34, 24, 24, 14, 14, 14, 15, 15, 15],
        rows,
        "D5",
        42,
    )
    rows = []
    for k, m in products.items():
        v = options[k]
        prereq = " AND ".join(
            " or ".join(map(name, group)) for group in v["requires_live"]
        )
        gate = v.get("objective_gate") or {}
        rows.append(
            [
                name(k),
                policy.FAMILY[k],
                host_link(k),
                prereq or "None",
                obj(gate.get("any_of", [])) or "None",
                ", ".join(f"{x} ≤ {y:.0%}" for x, y in v["max_error"].items())
                or "None",
                ", ".join(v["caps"]),
                ", ".join(m.tables),
                v["capex"],
                v["opex"],
                v["lead"],
                k,
            ]
        )
    sheet(
        "Catalogue",
        "03   /   Product dependencies",
        "Base prices precede tiers, add-ons, implementation, training and cutover. Tables are the product’s Workspace evidence scope. Check objective and data-quality gates separately.",
        [
            "Product",
            "Family",
            "Hosting",
            "Required live systems",
            "Required objective",
            "Error ceiling",
            "Base capabilities",
            "Workspace tables",
            "Setup $M",
            "Opex $M",
            "Lead rounds",
            "Product key",
        ],
        [29, 26, 31, 42, 32, 23, 45, 45, 13, 13, 14, 25],
        rows,
        "C5",
        70,
    )
    sheet(
        "Family roles",
        "04   /   Current strategic priorities",
        "Primary families can receive an extra gain. Shared and supporting products receive 1.00×. A mismatch reduces the offer. See the next sheet for the actual objective interaction.",
        ["Family", *[x["name"] for x in strategies.values()], "Members"],
        [30, 22, 21, 30, 19, 53],
        [
            [
                family,
                *[policy.role(s, k) for s in strategies],
                ", ".join(name(x) for x in products if policy.FAMILY[x] == family),
            ]
            for family in sorted(set(policy.FAMILY.values()))
            for k in [next(x for x in products if policy.FAMILY[x] == family)]
        ],
        height=60,
    )
    rows = []
    for s, strategy in strategies.items():
        for count in (1, 2, 3):
            for keys in combinations(objectives, count):
                fits = strategy["objective_fit"]
                opts = pack["constants"]["objectives"]
                coherence = mean(fits[k] for k in keys) * (
                    1 - opts["distraction_per_extra"] * (count - 1)
                )
                mult = (
                    opts["objective_mult_base"]
                    + opts["objective_mult_span"] * coherence
                )
                for k in products:
                    v = options[k]
                    ok = competition.gate_ok(v["objective_gate"], list(keys))
                    role = policy.role(s, k)
                    offer, fit = policy.multiplier(role, mult, False)
                    weights = v["objective_fit"]
                    joint = {
                        o: min(weights.get(o, 0), strategic_alignment.MAX_FIT) * fits[o]
                        for o in keys
                    }
                    best = max(joint, key=joint.get)
                    rate = (
                        joint[best] / strategic_alignment.MAX_FIT * fit
                        if role == "Primary"
                        else 0
                    )
                    rows.append(
                        [
                            strategy["name"],
                            obj(keys),
                            name(k),
                            role,
                            "Pass" if ok else "Locked",
                            coherence,
                            offer if ok else None,
                            obj([best]) if rate and ok else "—",
                            rate if ok else None,
                            host_link(k),
                            ", ".join(portfolio.PRODUCTS[k].addons) or "None",
                        ]
                    )
    assert len(rows) == 1792
    sheet(
        "Strategy and objectives",
        "05   /   All strategy, objective and product combinations",
        "Objective gate only. No transition, programme or outage. Extra rate is the potential gain per adopted unit, capped by remaining capability. A rate of 1 means up to 100% extra, never index points.",
        [
            "Strategy",
            "Selected objectives",
            "Product",
            "Role",
            "Objective gate",
            "Coherence",
            "Offer ×",
            "Strongest eligible objective",
            "Extra rate",
            "Host relationship",
            "Add-on",
        ],
        [32, 51, 30, 17, 16, 15, 14, 30, 14, 29, 18],
        rows,
        "D5",
        59,
    )
    rows = []
    for k, prod in portfolio.PRODUCTS.items():
        for a in prod.addons:
            spec = pack["addons"][a]
            rows.append(
                [
                    name(k),
                    a,
                    "0–100%",
                    spec["capex"],
                    spec["opex"],
                    ", ".join(f"{key} +{v}" for key, v in spec["caps"].items()),
                    {
                        "security": "Also reduces host outage risk by up to 75%",
                        "integration": "Also reduces connector risk by up to 75%",
                        "automation": "Supplier invoice matching",
                    }[a],
                ]
            )
    assert len(rows) == 8
    for t, spec in pack["tiers"].items():
        rows.append(
            [
                "All products",
                t,
                "Tier",
                None,
                None,
                f'Effect ×{spec["effect_multiplier"]}',
                f'Cost ×{spec["cost_multiplier"]}',
            ]
        )
    sheet(
        "Options and tiers",
        "06   /   Configuration choices",
        "Prices are base add-on charges at 100% in millions. Levels scale inputs linearly. Tier prices apply to implementation and support costs as configured.",
        [
            "Product",
            "Setting",
            "Range",
            "Setup $M",
            "Opex $M",
            "Capability at full level",
            "Other rule",
        ],
        [31, 21, 16, 14, 14, 41, 44],
        rows,
        height=52,
    )
    from app.transformation.receipt_delivery import BASE_RISK

    rows = []
    for host in portfolio.HOSTS:
        h = options[host]
        for k in products:
            if k in portfolio.HOSTS:
                continue
            rows.append(
                [
                    name(host),
                    name(k),
                    host_link(k),
                    h["capex"],
                    h["opex"],
                    h["lead"],
                    h["caps"]["it_monitoring"],
                    h["caps"]["platform_redundancy"],
                    BASE_RISK[host],
                    BASE_RISK[host] * 0.25,
                ]
            )
    assert len(rows) == 87
    sheet(
        "Host links",
        "07   /   Host and product relationships",
        "Indirect uses refer to a dependency on a separate hosted workload. Host inputs are decimals. Outage risk is per incident window. A 100% add-on adds 0.04 to each host capability.",
        [
            "Host",
            "Product",
            "Connection",
            "Setup $M",
            "Opex $M",
            "Lead",
            "Monitoring",
            "Redundancy",
            "Base risk",
            "Full security risk",
        ],
        [24, 31, 32, 14, 14, 12, 15, 16, 15, 17],
        rows,
        height=44,
    )
    proposals = [
        [
            "Cost leadership",
            "Operational excellence",
            "MES and purchasing",
            "Local continuity, process redesign and operator training",
            "Lower scrap and fewer stoppages reduce material use and unit cost. Reconcile production, consumption and margin.",
            "Disrupt the network or remove training. Unused automation cannot recover downtime.",
        ],
        [
            "Customer intimacy",
            "Customer and supplier intimacy",
            "CRM and order history",
            "Shared IDs, account ownership and trained service staff",
            "Resolve an eligible case before renewal. Track orders kept and lost, realized margin and churn by customer cohort.",
            "Delay the feed. A recovered case cannot also create a duplicate renewal.",
        ],
        [
            "Differentiation",
            "Innovation",
            "Quality inspection and product feedback",
            "Reliable production data, quality team and change authority",
            "Link resolved defects to lower returns and observed willingness to pay in premium segments.",
            "Test with no quality staff and with low premium demand.",
        ],
        [
            "Focus",
            "Improved decision making",
            "BI, segment reporting and order allocation",
            "Reliable segment IDs, current data and authority to reallocate stock",
            "Prioritize a declared segment under scarce supply. Measure segment fill, lost sales elsewhere and contribution margin.",
            "Remove reliable segment data or the capacity constraint.",
        ],
        [
            "Any strategy",
            "Improved decision making",
            "Reporting and forecasting",
            "Fresh linked data, competent planners and a changed order or staffing policy",
            "Measure forecast error, shortages, overtime and inventory holding cost relative to an unchanged plan.",
            "Keep the old decision and verify information alone changes no operational outcome.",
        ],
        [
            "Any strategy",
            "Operational excellence",
            "Hosting",
            "Local support for on-premises, capacity management for cloud, replication and tested failover for hybrid",
            "Measure throughput, lost work, stale records, outage minutes, support effort and total cost at different volumes.",
            "Compare identical workloads and rotate incident schedules. No universal host winner.",
        ],
    ]
    sheet(
        "Proposed rules",
        "08   /   Design hypotheses for review",
        "Proposals only. Each should change an identifiable business decision or transaction. No automatic points for selection.",
        [
            "Strategy",
            "Objective",
            "Systems",
            "Complementary assets",
            "Business result to verify",
            "Control test",
        ],
        [28, 32, 32, 45, 58, 45],
        proposals,
        height=91,
    )
    path = docs / "w14n-relationship-map.xlsx"
    book.save(path)
    from openpyxl import load_workbook

    checked = load_workbook(path, read_only=True)
    assert [w.max_row - 4 for w in checked] == [8, 22, 48, 32, 12, 1792, 12, 87, 6]
    checked.close()


if __name__ == "__main__":
    build()
