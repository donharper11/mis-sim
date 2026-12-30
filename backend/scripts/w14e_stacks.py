"""Matched W14E strategy and deployment replays. No changes to the case or engine."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from functools import partial
from statistics import mean

from app.transformation import competition, operations
from scripts.w11_pilot import command
from scripts.w14_diagnostics import NAMES, STRATEGIES, opening, plan

# Deployment hypotheses, fixed before comparing scores. A focus on industrial accounts
# combines service records with supplier visibility and routing.
STACKS = {
    "core": (),
    "legacy": (),
    "erp_only": (),
    "crm": ("salesforce",),
    "scm": ("scm_suite",),
    "mes": ("siemens_mes",),
    "plant": ("siemens_mes", "edge_kit"),
    "service": ("salesforce", "knowledge", "collab"),
    "quality": ("siemens_mes", "salesforce"),
    "industrial": ("scm_suite", "hubspot"),
}
STRATEGY = [
    "cost_leadership",
    "differentiation",
    "customer_supplier_intimacy",
    "focus_strategy",
]
OBJECTIVE = [
    "operational_excellence",
    "innovation",
    "customer_supplier_intimacy",
    "customer_supplier_intimacy",
]


def buy(key, **addons):
    return dict(
        buy=key,
        tier="standard",
        licences=1.0,
        train=0.8,
        rollout="role",
        cutover="phased",
        addons=addons,
    )


def owners(stack):
    extras = STACKS[stack]
    return dict(
        orders=next((k for k in extras if k in ("salesforce", "hubspot")), "kingdee"),
        inventory="scm_suite" if "scm_suite" in extras else "kingdee",
        receivables="kingdee",
    )


def technology(stack, t):
    extra = STACKS[stack]
    if stack == "legacy":
        return []
    if stack == "erp_only" and t in (3, 4):
        return [dict(ap_parallel="kingdee") if t == 3 else dict(ap_transfer="kingdee")]
    if t == 1:
        return [buy("kingdee", automation=100)]
    if t == 2:
        return [buy(k) for k in extra]
    if t == 3:
        return [buy("integration", integration=100), dict(ap_parallel="kingdee")]
    if t == 4:
        return [dict(ap_transfer="kingdee"), command("service", "integration")]
    if t in (5, 6):
        actions = [
            command(module, target, "test" if t == 5 else "deploy")
            for module, target in owners(stack).items()
        ]
        if t == 6:
            actions.extend(
                command("service", k) for k in extra if k not in owners(stack).values()
            )
        return actions
    return []


def run(job, native=True, *, observe=None, effects=None, operating_returns=False, strategic_alignment=False, family_priorities=False):
    stack, strategy, objective, seat = job
    block, state, h = json.loads(opening(
        market_rules=True, erp_sharing=native, operating_returns=operating_returns,
        strategic_alignment=strategic_alignment,
        family_priorities=family_priorities,
    ))
    section = competition.section_from_state(block, state, h)
    key = str(seat)
    rows = []
    for t in range(1, 11):
        decisions = {
            f.key: plan(STRATEGIES[(int(f.key) - 1) % 4], t) for f in section.teams
        }
        actions = technology(stack, t)
        for a in actions:
            if "buy" in a:
                operations.check_purchase(block, a["buy"], a["addons"])
        decisions[key] = (
            [dict(strategy=strategy), dict(objectives=[objective])] if t == 1 else []
        ) + actions
        r = competition.run_round(section, decisions, effects(t, key) if effects else None)[key]
        im = r["implementations"]
        if t >= 6 and stack != "legacy":
            assert all(im["books"][k]["owner"] == v for k, v in owners(stack).items())
            assert set(im["services"]) == (
                set() if stack == "erp_only" else {"integration", *STACKS[stack]}
            ) - set(owners(stack).values())
        sales = r["payables"]["sales"]
        kpis = r["kpis"]
        row = dict(
            stack=stack,
            strategy=strategy,
            objective=objective,
            company=NAMES[seat - 1],
            round=t,
            score=r["firm_score"] * 100,
            cpi=r["cumulative_score"] * 100,
            net=r["income_statement"]["net_income"],
            budget=r["budget_left"],
            connected=int(sales["connected"]),
            shipments=sales["shipped_milli"] / 1000,
            returned=sales["returned_milli"] / 1000,
            matched=r["payables"]["matched"],
            service=r["operating_value"]["experience"],
            **{
                k: kpis[k]
                for k in (
                    "yield",
                    "cost_kwh",
                    "on_time",
                    "op_margin",
                    "uptime",
                    "supplier_fill",
                    "ap_match",
                    "churn",
                )
            },
            **{k: v * 100 for k, v in r["perspectives"].items()},
            **{
                unit + "_" + m: r["units"][unit][m]
                for unit in ("operations", "service", "procurement", "sales_marketing")
                for m in ("fit", "adoption")
            },
            **{
                cap: r["capabilities"].get(cap, 0)
                for cap in (
                    "production_execution",
                    "quality_spc",
                    "customer_360",
                    "service_case_mgmt",
                    "transport_management",
                    "inventory_tracking",
                )
            },
            technology=json.dumps(actions, sort_keys=True),
        )
        if observe:
            row.update(observe(section, key, r))
        rows.append(row)
        if abs(mean(x["score"] for x in rows) - row["cpi"]) > 1e-8:
            raise ValueError("Unexpected cumulative score")
    return rows


def jobs():
    for stack, i, seat in product(STACKS, range(4), range(1, 7)):
        yield stack, STRATEGY[i], OBJECTIVE[i], seat
    # Cross the two objectives independently of strategy in the principal contrast.
    for stack, i, seat in product(("core", "plant", "service"), (0, 2), range(1, 7)):
        yield stack, STRATEGY[i], OBJECTIVE[2 - i], seat


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["previous"]):
        raise SystemExit("Optional argument is previous")
    worker = partial(run, native=not sys.argv[1:])
    with ProcessPoolExecutor(8) as pool:
        for i, rows in enumerate(pool.map(worker, jobs())):
            if not i:
                writer = csv.DictWriter(sys.stdout, fieldnames=rows[0])
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
