"""Matched trials with and without specialist work. Deployment decisions are identical."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean
from scripts.w14e_stacks import (
    STACKS,
    STRATEGIES,
    STRATEGY,
    NAMES,
    plan,
    competition,
    opening,
)
from scripts.w15_processes import decisions


def trial(job, *, delay=None):
    stack, i, seat, pilot = job
    STACKS["design"] = ("knowledge",)
    section = competition.section_from_state(
        *json.loads(opening(*([True] * 7), specialists=pilot))
    )
    key = str(seat)
    rows = []
    for t in range(1, 11):
        plans = {
            f.key: plan(STRATEGIES[(int(f.key) - 1) % 4], t) for f in section.teams
        }
        plans[key] = decisions(stack, i, t, "full")
        effects = None
        if delay is not None and t >= 5:
            issue = "delayed" if t == delay else None
            effects = {key: {"receipt_conditions": {"integration": issue}}}
        r = competition.run_round(section, plans, effects)[key]
        p = r["operating_value"].get("specialist") or {}
        s = r["payables"]["sales"]
        assert abs(r["trial_balance_sum"]) < 1e-6
        assert all(
            abs(x["residual"]) < 1e-8
            for x in r["bridges"]["share"]["segments"].values()
        )
        rows.append(
            dict(
                stack=stack,
                strategy=STRATEGY[i],
                firm=NAMES[seat - 1],
                pilot=pilot,
                period=t,
                score=r["firm_score"] * 100,
                cumulative=r["cumulative_score"] * 100,
                net_M=r["income_statement"]["net_income"],
                revenue_M=r["revenue"],
                blocked=p.get("blocked"),
                coverage=p.get("coverage", 0),
                target=p.get("target"),
                shipped=s["shipped_milli"],
                returned=s["returned_milli"],
                **{
                    k: sum(x["shipped_milli"] for x in s["rows"] if x["segment"] == k)
                    for k in sorted(r["segment_offers"])
                },
            )
        )
    assert abs(mean(x["score"] for x in rows) - rows[-1]["cumulative"]) < 1e-8
    return rows


if __name__ == "__main__":
    for enabled in (True, False):
        opening(*([True] * 7), specialists=enabled)
    jobs = list(product(("design", "scm", "core"), (1, 3), range(1, 7), (True, False)))
    with ProcessPoolExecutor(8) as pool:
        for n, rows in enumerate(pool.map(trial, jobs)):
            if n == 0:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=rows[0], lineterminator="\n"
                )
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
