"""Matched W16 ten-round deployment and complementary asset trials."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

from scripts.w14e_stacks import STRATEGIES, STRATEGY, NAMES, plan, competition, opening
from scripts.w15_processes import decisions


def replay(job):
    stack, i, seat, case = job
    section = competition.section_from_state(
        *json.loads(opening(True, True, True, True, True, True, True))
    )
    key = str(seat)
    rows = []
    for t in range(1, 11):
        plans = {
            f.key: plan(STRATEGIES[(int(f.key) - 1) % 4], t) for f in section.teams
        }
        plans[key] = decisions(stack, i, t, case)
        effects = (
            {key: {"receipt_conditions": {"integration": "failed"}}}
            if case == "offline" and t >= 5
            else None
        )
        if case.startswith("delay_") and t >= 5:
            issue = "delayed" if case == f"delay_{t}" else None
            effects = {key: {"receipt_conditions": {"integration": issue}}}
        r = competition.run_round(section, plans, effects)[key]
        p = r["processes"]
        activity = r["customers"]["activity"]
        assert all(
            abs(b["residual"]) < 1e-8
            for b in r["bridges"]["share"]["segments"].values()
        )
        assert abs(r["trial_balance_sum"]) < 1e-6
        assert (
            sum(x["sales_cents"] for x in activity)
            == r["payables"]["sales"]["revenue_cents"]
        )
        assert (
            sum(x["collected_cents"] for x in activity)
            == r["payables"]["sales"]["collected_cents"]
        )
        assert (
            sum(x["materials_cents"] for x in activity)
            == r["payables"]["stock"]["cogs_cents"]
        )
        assert (
            sum(x["service_cost_cents"] for x in activity)
            == r["administration"]["overhead"]["account_service"]
        )
        assert (
            abs(
                sum(x["fulfillment_cents"] for x in activity)
                + r["customers"]["unallocated_cents"]
                - r["income_statement"]["flex_cost"] * 1e8
            )
            < 1.01
        )
        rows.append(
            dict(
                stack=stack,
                strategy=STRATEGY[i],
                firm=NAMES[seat - 1],
                case=case,
                period=t,
                score=r["firm_score"] * 100,
                cumulative=r["cumulative_score"] * 100,
                net_M=r["income_statement"]["net_income"],
                revenue_M=r["revenue"],
                renewed=sum(x["outcome"] == "Renewed" for x in activity),
                lost=sum(x["outcome"] == "Lost" for x in activity),
                priority=sum(x["service_per_unit_cents"] > 0 for x in activity),
                booked_repeat=sum(
                    x["ordered_milli"] for x in activity if x["outcome"] == "Renewed"
                )
                / 1000,
                contribution_M=sum(x["contribution_cents"] for x in activity) / 1e8,
                customer_cost_M=sum(x["service_cost_cents"] for x in activity) / 1e8,
                on_time=r["kpis"]["on_time"],
                cases=p["renewals"]["used"] // 60,
                setups_saved=p["schedule"]["before"] - p["schedule"]["after"],
                **{
                    k: r["kpis"][k]
                    for k in (
                        "yield",
                        "churn",
                        "nps",
                        "cost_kwh",
                        "fill",
                        "share",
                        "op_margin",
                    )
                },
                **{k: v * 100 for k, v in r["perspectives"].items()},
            )
        )
    assert abs(mean(x["score"] for x in rows) - rows[-1]["cumulative"]) < 1e-8
    return rows


if __name__ == "__main__":
    jobs = list(
        product(
            ("crm", "mes"),
            (0, 2),
            range(1, 7),
            ("full", "basic", "low_training", "offline"),
        )
    ) + list(product(("core",), (0, 2), range(1, 7), ("full",)))
    opening(True, True, True, True, True, True, True)
    with ProcessPoolExecutor(10) as pool:
        for n, rows in enumerate(pool.map(replay, jobs)):
            if not n:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=rows[0], lineterminator="\n"
                )
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
