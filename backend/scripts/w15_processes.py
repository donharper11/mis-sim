"""Matched W15 ten-round deployment and complementary asset trials."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

from scripts.w14e_stacks import (
    STRATEGIES,
    STRATEGY,
    OBJECTIVE,
    NAMES,
    technology,
    plan,
    competition,
    opening,
)


def decisions(stack, i, t, case):
    actions = technology(stack, t) if t <= 4 else []
    if t == 1:
        actions = [
            dict(strategy=STRATEGY[i]),
            dict(objectives=[OBJECTIVE[i]]),
        ] + actions
    if t == 2:
        for a in actions:
            if case != "basic":
                a.update(redesign=100, rights=100)
            if case == "low_training":
                a["train"] = 0.1
    if t in (4, 5):
        actions += technology(stack, t + 1)
    return actions


def replay(job):
    stack, i, seat, case = job
    section = competition.section_from_state(
        *json.loads(opening(True, True, True, True, True, True))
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
        r = competition.run_round(section, plans, effects)[key]
        p = r["processes"]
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
    opening(True, True, True, True, True, True)
    with ProcessPoolExecutor(10) as pool:
        for n, rows in enumerate(pool.map(replay, jobs)):
            if not n:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=rows[0], lineterminator="\n"
                )
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
