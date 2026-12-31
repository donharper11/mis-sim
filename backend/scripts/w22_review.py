"""Matched capability and organizational readiness trials on the pinned W22 engine."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean
from math import isclose
from scripts.w19_trials import (
    STACKS,
    STRATEGIES,
    STRATEGY,
    NAMES,
    plan,
    competition,
    opening,
    actions,
)

APPS = ("siemens_mes", "knowledge", "salesforce", "scm_suite")
CONTROL = (
    "no_redesign_rights",
    "low_training",
    "standard_connector",
    "w19_engine",
    "no_bi",
    "no_specialist",
    "single_objective",
)
PAIRS = (2, 3, 0, 1)


def jobs():
    for i, j in product(range(4), repeat=2):
        yield from ((i, j, "prepared", seat) for seat in range(1, 7))
    for case, i in product(CONTROL, range(4)):
        yield from ((i, i, case, seat) for seat in range(1, 7))
    for i, case in [(1, "staged"), (2, "dss"), (3, "with_hubspot")]:
        yield from ((i, i, case, seat) for seat in range(1, 7))


def additional():
    # Post-review controls for the joint effect of BI and a specialist,
    # plus the best observed alternative combined with the intended system.
    for i, seat in product(range(4), range(1, 7)):
        yield i, i, "erp_only", seat
        yield i, PAIRS[i], "w19_pair", seat
        if i in (1, 3):
            yield i, i, "with_salesforce", seat


def commands(i, j, case, t):
    apps = [] if case in ("no_specialist", "erp_only") else [APPS[j]]
    if case == "with_hubspot":
        apps.append("hubspot")
    if case == "with_salesforce":
        apps.append("salesforce")
    if case not in ("no_bi", "erp_only"):
        apps.append("decision_modeler" if case == "dss" else "power_bi")
    STACKS["review"] = tuple(apps)
    orders = actions("review", i, t, "premium_ess", case != "standard_connector")
    for a in orders:
        if "objectives" in a and case != "single_objective":
            a["objectives"].append("improved_decision_making")
        if "strategy" in a and case == "staged":
            a["assurance_launch"] = "staged"
        if "buy" in a and a["buy"] != "integration":
            level = 0 if case == "no_redesign_rights" else 100
            a.update(redesign=level, rights=level)
            if case == "low_training":
                a["train"] = 0.1
    # Adding Salesforce alongside a second specialist exceeds the R2 budget.
    # Defer the one-quarter BI purchase, preserving the R5 activation date.
    if case == "with_salesforce":
        if t == 2:
            orders = [a for a in orders if a.get("buy") != "power_bi"]
        if t == 3:
            from scripts.w14e_stacks import buy

            orders.append(dict(buy("power_bi"), redesign=100, rights=100))
    return orders


def run(job, *, commercial=False):
    i, j, case, seat = job
    section = competition.section_from_state(
        *json.loads(
            opening(
                *([True] * 10),
                planning=case not in ("w19_engine", "w19_pair"),
                commercial=commercial and case not in ("w19_engine", "w19_pair"),
            )
        )
    )
    key = str(seat)
    rows = []
    for t in range(1, 11):
        plans = {
            f.key: plan(STRATEGIES[(int(f.key) - 1) % 4], t) for f in section.teams
        }
        plans[key] = commands(i, j, case, t)
        r = competition.run_round(section, plans)[key]
        sales = r["payables"]["sales"]
        p = r["operating_value"].get("planning", {})
        income = r["income_statement"]
        assert abs(r["trial_balance_sum"]) < 1e-6
        assert all(
            abs(x["residual"]) < 1e-8
            for x in r["bridges"]["share"]["segments"].values()
        )
        assert isclose(r["firm_score"], mean(r["perspectives"].values()), abs_tol=1e-9)
        rows.append(
            dict(
                strategy=STRATEGY[i],
                app=APPS[j] if case not in ("no_specialist", "erp_only") else "none",
                case=case,
                firm=NAMES[seat - 1],
                period=t,
                score=r["firm_score"] * 100,
                cumulative=r["cumulative_score"] * 100,
                **{k: 100 * v for k, v in r["perspectives"].items()},
                **{
                    k: income[k]
                    for k in (
                        "net_income",
                        "revenue",
                        "it_opex",
                        "flex_cost",
                        "inventory_carry",
                        "depreciation",
                        "change_expense",
                        "materials_cogs",
                    )
                },
                **{
                    k: r["kpis"][k]
                    for k in (
                        "fill",
                        "forecast_accuracy",
                        "on_time",
                        "op_margin",
                        "nps",
                        "churn",
                        "yield",
                        "share",
                    )
                },
                orders=sales["ordered_milli"],
                shipped=sales["shipped_milli"],
                backlog=sales["open_milli"],
                reserve=p.get("reserve_milli", 0),
                seasonal=r["outlook"].get("seasonal_share", 0),
                retries=len(r["connector"]["retries"]),
                cases=r["processes"]["renewals"]["used"] // 60,
                minutes=r["processes"]["schedule"]["saved_minutes"],
                **{"idx_" + k: v for k, v in r["kpi_indices"].items()},
            )
        )
        if commercial and "commercial" in r:
            target = r["commercial"]["premium_ess"]
            offers = [v.get("commitment") or {} for v in r["segment_offers"].values()]
            rows[-1].update(
                target_contribution=target["contribution_cents"] / 1e8,
                target_share=target["penetration"],
                target_offered=target["offered_milli"],
                target_kept=target["retained_milli"],
                releases=sum(bool(o.get("released")) for o in offers),
                priced=sum(bool(o.get("innovation_premium")) for o in offers),
            )
        assert isclose(
            rows[-1]["cumulative"], mean(x["score"] for x in rows), abs_tol=1e-9
        )
    return rows


if __name__ == "__main__":
    for enabled in (True, False):
        opening(*([True] * 10), planning=enabled)
    with ProcessPoolExecutor(10 if "--additional" in sys.argv else 12) as pool:
        for n, rows in enumerate(
            pool.map(run, additional() if "--additional" in sys.argv else jobs())
        ):
            if n == 0:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=rows[0], lineterminator="\n"
                )
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
