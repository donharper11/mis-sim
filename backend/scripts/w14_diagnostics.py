"""Matched W14 experiments. Run python -m scripts.w14_diagnostics > diagnostics.csv."""

import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

from app.simulation.content import load_runtime_pack
from app.transformation import handover, operations
from app.transformation.competition import run_round, section_from_state
from scripts.w11_pilot import PACK, command

NAMES = [
    "Ampfield Energy",
    "Cellmark Power",
    "Northstar Cell Works",
    "Kestrel Batteries",
    "Helio Storage",
    "Brimstone Cells",
]
CORE_CASES = [
    "hold",
    "email_only",
    "innovation",
    "differentiate",
    "erp_basic",
    "erp_advanced",
    "erp_premium",
    "automation_0",
    "automation_50",
    "link_0",
    "link_50",
    "crm_basic",
    "crm_premium",
    "crm_low_training",
    "email",
    "skip_cutover",
    "late_cutover",
    "no_crm",
    "no_service",
    "cloud",
    "security",
    "cloud_premium",
]


@lru_cache
def opening(market_rules=False, erp_sharing=False, operating_returns=False, strategic_alignment=False, family_priorities=False, processes=False, customers=False, specialists=False, commitments=False, continuity=False, planning=False, commercial=False, shadow=False):
    c = operations.configure(
        load_runtime_pack(PACK).transformation,
        operations.CONTROL_PROFILE,
        enterprise=True,
        implementation=4,
        trained_use=market_rules or os.environ.get("W14_TRAINED_USE") == "1",
        workload_hosts=market_rules or os.environ.get("W14_WORKLOAD_HOSTS") == "1",
        market_rules=market_rules,
        erp_sharing=erp_sharing,
        operating_returns=operating_returns,
        strategic_alignment=strategic_alignment,
        family_priorities=family_priorities,
        processes=processes,
        customers=customers,
        specialists=specialists,
        commitments=commitments,
        continuity=continuity,
        planning=planning,
        commercial=commercial,
        shadow=shadow,
        limited=False,
    )
    specs = [
        dict(key=str(i + 1), name=name, strategy="cost_leadership", objectives=[])
        for i, name in enumerate(NAMES)
    ]
    state, h = handover.generate(c, specs)
    return json.dumps([dict(c["competition"], legacy_year=True), state, h])


EXTENDED_CASES = [
    "diff_innovation",
    "crm_alternate",
    "crm_full_training",
    "host",
    "host_secure",
    "host_max",
    "host_basic",
    "host_premium",
    "erp_full_training",
    "erp_low_training",
    "rollout",
    "half_licences",
]
STRATEGIES = ["base", "diff_innovation", "intimacy", "focus"]
MARKETS = [
    "field_" + rival + "_" + str(i) for rival in ("diff", "mixed") for i in range(4)
]


def plan(case, t):
    if case == "host_inventory":
        actions = plan("host", t)
        if t in (7, 8):
            actions.append(command("inventory", "custom_erp", "test" if t == 7 else "deploy"))
        return actions
    if case.startswith("host"):
        return {
            1: [
                dict(objectives=["operational_excellence"]),
                dict(
                    buy="cloud",
                    tier={"host_basic": "basic", "host_premium": "premium"}.get(
                        case, "standard"
                    ),
                    train=0.8,
                    addons={
                        "security": {"host_secure": 50, "host_max": 100}.get(case, 0)
                    },
                ),
            ],
            3: [dict(buy="custom_erp", train=0.8, addons=dict(automation=100))],
            7: [dict(ap_parallel="custom_erp", host="cloud")],
            8: [dict(ap_transfer="custom_erp", host="cloud")],
        }.get(t, [])
    a = []
    if t == 1:
        a.append(
            dict(
                objectives=[
                    "innovation"
                    if case in ("innovation", "diff_innovation")
                    else "operational_excellence"
                ]
            )
        )
        if case in ("differentiate", "diff_innovation"):
            a.append(dict(strategy="differentiation"))
        if case in ("intimacy", "focus"):
            a = [
                dict(objectives=["customer_supplier_intimacy"]),
                dict(
                    strategy="customer_supplier_intimacy"
                    if case == "intimacy"
                    else "focus_strategy"
                ),
            ]
        if case in ("email", "email_only"):
            a.append(dict(existing_training="email", train=1))
    if case in ("hold", "email_only"):
        return a

    def tier(prefix):
        return (
            case[len(prefix) :]
            if case.startswith(prefix)
            and case[len(prefix) :] in ("basic", "advanced", "premium")
            else "standard"
        )

    if t == 1:
        a.append(
            dict(
                buy="kingdee",
                tier=tier("erp_"),
                train={"erp_full_training": 1, "erp_low_training": 0.1}.get(case, 0.8),
                addons=dict(
                    automation={"automation_0": 0, "automation_50": 50}.get(case, 100)
                ),
            )
        )
    if t == 2:
        if case != "no_crm":
            a.append(
                dict(
                    buy="salesforce",
                    train={"crm_low_training": 0.1, "crm_full_training": 1}.get(
                        case, 0.8
                    ),
                    rollout="basic" if case == "rollout" else "role",
                    licences=0.5 if case == "half_licences" else 1,
                    tier=tier("crm_"),
                )
            )
        if case in ("cloud", "security", "cloud_premium"):
            a.append(
                dict(
                    buy="cloud",
                    tier=tier("cloud_"),
                    addons=dict(security=100 if case == "security" else 0),
                    train=0.8,
                )
            )
    if t == 3:
        a.extend(
            [
                dict(ap_parallel="kingdee"),
                dict(
                    buy="integration",
                    train=0.8,
                    addons=dict(
                        integration={"link_0": 0, "link_50": 50}.get(case, 100)
                    ),
                ),
            ]
        )
    if t == 4:
        a.append(dict(ap_transfer="kingdee"))
        if case != "no_service":
            a.append(command("service", "integration"))
    if case != "no_crm":
        if t == 5:
            a.append(command("orders", "salesforce", "test", case == "late_cutover"))
        if t == 6 and case == "late_cutover":
            a.append(command("orders", "salesforce", "test"))
        if t == (7 if case == "late_cutover" else 6) and case != "skip_cutover":
            a.append(command("orders", "salesforce", "deploy"))
    if case == "crm_alternate":
        a = json.loads(json.dumps(a).replace("salesforce", "hubspot"))
    return a


def play(args):
    case, key = args
    # The two synthetic sensitivities edit private copies after the inherited year.
    block, state, h = json.loads(opening())
    if case == "diff_cost_price":
        block["strategies"]["differentiation"]["price_policy"] = block["strategies"][
            "cost_leadership"
        ]["price_policy"].copy()
    if case == "sales_preferences":
        weights = block["unit_cap_prefs"]["sales_marketing"]
        for target, other in [
            ("service_case_mgmt", "customer_analytics"),
            ("customer_360", "ai_churn_prediction"),
            ("customer_portal", "servitization"),
            ("sales_pipeline", "enterprise_collaboration"),
        ]:
            weights[target], weights[other] = weights[other], weights[target]
    s = section_from_state(block, state, h)
    out = []
    for t in range(1, 11):
        cmds = {f.key: plan(case if f.key == key else "base", t) for f in s.teams}
        if case == "diff_cost_price":
            cmds[key] = plan("diff_innovation", t)
        if case == "diff_no_crm":
            cmds[key] = plan("no_crm", t)
            if t == 1:
                cmds[key][:1] = plan("diff_innovation", t)[:2]
        if case in MARKETS:
            _, field, index = case.split("_")
            cmds = {
                f.key: plan(
                    STRATEGIES[int(index)]
                    if f.key == key
                    else (
                        "diff_innovation"
                        if field == "diff"
                        else STRATEGIES[(int(f.key) - 1) % 4]
                    ),
                    t,
                )
                for f in s.teams
            }
        try:
            reports = run_round(s, cmds)
        except Exception as exc:
            raise ValueError((case, key, t, str(exc))) from exc
        for team in s.teams:
            scores = [r["firm_score"] for r in team.records if r["round"] > 0]
            assert (
                len(scores) == t
                and abs(sum(scores) / t - reports[team.key]["cumulative_score"]) < 1e-10
            )
        for k, r in reports.items():
            if key and k != key:
                continue
            p = r["payables"]
            u = r["units"]
            for name, unit in u.items():
                fit = sum(
                    w * r["cap_offer"].get(cap, 0)
                    for cap, w in block["unit_cap_prefs"][name].items()
                )
                assert abs(fit - unit["fit"]) < 1e-9
            out.append(
                dict(
                    case=case,
                    company=NAMES[int(k) - 1],
                    round=t,
                    score=r["firm_score"] * 100,
                    cpi=r["cumulative_score"] * 100,
                    rank=r["rank"],
                    net_usd=round(1e6 * r["income_statement"]["net_income"], 2),
                    cash_usd=round(
                        1e6 * (r["cash_flow"]["cfo"] + r["cash_flow"]["cfi"]), 2
                    ),
                    **{n: v * 100 for n, v in r["perspectives"].items()},
                    trained=r["kpis"]["trained"] * 100,
                    uptime=r["kpis"]["uptime"],
                    ap=r["kpis"]["ap_match"],
                    matched=p["matched"],
                    wrong=p["controls"]["incorrect"],
                    interruptions=sum(bool(x["interruption"]) for x in p["rows"]),
                    shipments=p["sales"]["shipped_milli"] / 1000,
                    orders=r["implementations"]["books"]["orders"]["owner"],
                    **{
                        name + "_" + m: 100 * v[m]
                        for name, v in u.items()
                        for m in ("fit", "adoption")
                    },
                    commands=json.dumps(cmds[k], sort_keys=True),
                )
            )
    return out


VARIANTS = (
    CORE_CASES
    + EXTENDED_CASES
    + ["intimacy", "focus", "diff_cost_price", "diff_no_crm"]
    + MARKETS
)
if __name__ == "__main__":
    if set(sys.argv[1:]) - set(VARIANTS) - {"host_inventory"}:
        raise SystemExit("Unknown scenario")
    tasks = [(v, None) for v in ("base", "sales_preferences")] + [
        (v, str(i)) for v in (sys.argv[1:] or VARIANTS) for i in range(1, 7)
    ]
    with ProcessPoolExecutor(4) as pool:
        for i, rows in enumerate(pool.map(play, tasks)):
            if not i:
                w = csv.DictWriter(sys.stdout, fieldnames=rows[0])
                w.writeheader()
            w.writerows(rows)
            sys.stdout.flush()
