"""Six-firm trials of quality offers, market commitments and connector availability."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

from scripts.w18_trials import (
    STACKS,
    STRATEGIES,
    STRATEGY,
    NAMES,
    plan,
    competition,
    opening,
    decisions,
)


def start(recovery):
    return competition.section_from_state(
        *json.loads(opening(*([True] * 9), continuity=recovery))
    )


def actions(stack, i, t, target, premium):
    STACKS["design"] = ("knowledge",)
    orders = decisions(stack, i, t, "full")
    for order in orders:
        if i == 3 and "strategy" in order and target:
            order["focus_segment"] = target
        if premium and order.get("buy") == "integration":
            order["tier"] = "premium"
    return orders


def trial(job):
    stack, i, seat, target, premium, recovery, condition = job
    section = (
        competition.section_from_state(*json.loads(opening(*([True] * 8))))
        if condition == "w18"
        else start(recovery)
    )
    key = str(seat)
    rows = []
    for t in range(1, 11):
        plans = {
            f.key: plan(STRATEGIES[(int(f.key) - 1) % 4], t) for f in section.teams
        }
        plans[key] = actions(stack, i, t, target, premium)
        effects = None
        if t >= 5 and condition not in ("native", "w18"):
            issue = condition if t == 8 and condition != "available" else None
            effects = {key: dict(receipt_conditions=dict(integration=issue))}
        r = competition.run_round(section, plans, effects)[key]
        p = r["operating_value"]["specialist"] or {}
        sales = r["payables"]["sales"]
        assert abs(r["trial_balance_sum"]) < 1e-6
        assert all(
            abs(x["residual"]) < 1e-8
            for x in r["bridges"]["share"]["segments"].values()
        )
        # Exclude renewed contracts with independently negotiated terms.
        # Use the original offer on carried spot orders and net out credits.
        spot_premium = 0
        for line in sales["rows"]:
            origin = section.teams[seat - 1].records[line["origin"] + 3]
            if line["origin"] <= 0:
                continue
            segment = line["segment"]
            offer = origin["segment_offers"][segment]
            surcharge = offer.get("commitment", {}).get("premium", 0)
            if not surcharge or any(
                a["status"] == "Renewed" and a["customer"] == line["customer"]
                for a in origin["operating_value"]["agreements"][segment]
            ):
                continue
            reference = offer["price"] / offer["price_factor"]
            delta = line["price_cents"] - round(
                (offer["price"] - surcharge * reference) * 1e8
            )
            spot_premium += (
                delta * (line["shipped_milli"] - line["returned_milli"]) / 1000
            )
        rows.append(
            dict(
                stack=stack,
                strategy=STRATEGY[i],
                firm=NAMES[seat - 1],
                target=target,
                premium=premium,
                recovery=recovery,
                condition=condition,
                period=t,
                cumulative=r["cumulative_score"] * 100,
                score=r["firm_score"] * 100,
                net_M=r["income_statement"]["net_income"],
                revenue_M=r["revenue"],
                blocked=p.get("blocked"),
                coverage=p.get("coverage", 0),
                buffer_milli=p.get("buffer_milli", 0),
                assurance_quotes=sum(
                    o.get("commitment", {}).get("premium", 0) > 0
                    for o in r["segment_offers"].values()
                ),
                retries=len(r.get("connector", {}).get("retries", [])),
                shipped=sales["shipped_milli"],
                returned=sales["returned_milli"],
                spot_assurance_M=spot_premium / 1e8,
                orders=sales["ordered_milli"],
                open_milli=sales["open_milli"],
                lost_milli=sales["cancelled_milli"],
                flex_M=r["ops"]["flex_cost"],
                **{
                    k: r["kpis"][k]
                    for k in (
                        "fill",
                        "share",
                        "op_margin",
                        "on_time",
                        "nps",
                        "forecast_accuracy",
                    )
                },
                **{k: 100 * v for k, v in r["perspectives"].items()},
                target_shipped=sum(
                    x["shipped_milli"] for x in sales["rows"] if x["segment"] == target
                ),
                target_due=sum(
                    x["ordered_milli"] for x in sales["rows"] if x["segment"] == target
                ),
                carry_M=r["ops"]["carry_cost"],
                inventory=r["ops"]["end_inventory"],
            )
        )
    assert abs(mean(x["score"] for x in rows) - rows[-1]["cumulative"]) < 1e-8
    return rows


def jobs():
    for stack, i, seat in product(("design", "scm", "core"), (1, 3), range(1, 7)):
        target = "premium_ess" if i == 3 else None
        if i == 1 and stack == "design":
            yield stack, i, seat, target, False, False, "w18"
        yield stack, i, seat, target, False, True, "native"
        if i != 3 or stack != "scm":
            yield stack, i, seat, target, True, True, "native"
        if i == 3 and stack == "scm":
            for alt in (None, "service_industrial", "volume_oem", "innovation_ev"):
                yield stack, i, seat, alt, False, True, "native"
            for condition, recovery in product(
                ("native", "failed", "available", "delayed"), (False, True)
            ):
                yield stack, i, seat, target, True, recovery, condition


if __name__ == "__main__":
    for enabled in (True, False):
        start(enabled)
    with ProcessPoolExecutor(10) as pool:
        for n, rows in enumerate(pool.map(trial, jobs())):
            if n == 0:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=rows[0], lineterminator="\n"
                )
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
