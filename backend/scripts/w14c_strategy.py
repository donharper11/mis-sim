"""Offline W14C strategy diagnostics. Run python -m scripts.w14c_strategy > strategy.csv."""

import csv
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from itertools import product
from statistics import mean
from unittest.mock import patch

from app.transformation import competition as engine
from scripts.w14_diagnostics import NAMES, command, opening, plan

# Bits select differentiation pricing, segment affinity and technology alignment.
CASES = [("standard", i) for i in range(8)] + list(
    product(("hold", "supply", "breakeven", "margin_5", "price_saturation"), (0, 7))
)


def decisions(scenario, mask, t):
    actions = plan("diff_innovation" if mask & 4 else "base", t)
    if mask and not mask & 4 and t == 1:
        actions.insert(1, dict(strategy="differentiation"))
    if scenario == "hold":
        return [a for a in actions if "objectives" in a or "strategy" in a]
    if scenario == "supply":
        if t == 2:
            return [dict(buy="scm_suite", train=0.8)]
        if t in (5, 6):
            return [command("inventory", "scm_suite", "test" if t == 5 else "deploy")]
    return actions


def interventions(stack, scenario, block):
    """Temporary market-wide sensitivities restricted to this worker and replay."""
    if scenario in ("breakeven", "margin_5"):
        for strategy in block["strategies"].values():
            strategy["price_policy"]["min_margin"] = (
                0 if scenario == "breakeven" else 0.05
            )
    if scenario == "price_saturation":
        utility = engine.segment_utility

        def saturate(seg, attrs):
            value = min(attrs.get("price_value", 0), seg["ideals"]["price_value"])
            return utility(seg, dict(attrs, price_value=value))

        stack.enter_context(patch.object(engine, "segment_utility", saturate))


def observe(block, r):
    q = r["economics"]
    market = block["constants"]["market"]
    sales = r["payables"]["sales"]
    inc = r["income_statement"]
    row = dict(
        cpi=100 * r["cumulative_score"],
        score=100 * r["firm_score"],
        demand=sum(r["demand_by_segment"].values()),
        shipped=sales["shipped_milli"] / 1000,
        price=100 * r["price_factor"],
        net=inc["net_income"],
        revenue=inc["revenue"],
        margin=100 * r["kpis"]["op_margin"],
        floor_count=0,
        cheap_count=0,
        offers=0,
        **{k: 100 * v for k, v in r["perspectives"].items()},
    )
    for seg in block["segments"]:
        k = seg["key"]
        offer = r["segment_offers"][k]
        row[k] = r["demand_by_segment"][k]
        if offer["presence"] <= 0:
            continue
        row["offers"] += 1
        raw = q["proposed"] / q["reference"]
        offset = offer["price_offset"]
        unfloored = engine.clamp(
            raw + offset, market["price_factor_min"], market["price_factor_max"]
        )
        row["floor_count"] += int(offer["price_factor"] > unfloored + 1e-9)
        value = 0.5 + (1 - offer["price_factor"]) * market["price_sensitivity"]
        row["cheap_count"] += int(value > seg["ideals"]["price_value"] + 1e-9)
    for k, v in r["kpi_indices"].items():
        spec = block["kpis"][k]
        row["points_" + k] = (
            100 * v * spec["weight"] * block["perspectives"][spec["perspective"]]
        )
    if (
        abs(sum(v for k, v in row.items() if k.startswith("points_")) - row["score"])
        > 1e-8
    ):
        raise ValueError("KPI weights do not reconcile")
    return row


def replay(job):
    scenario, mask, seat = job
    block, state, h = json.loads(opening())
    strategies = block["strategies"]
    for bit, field in [
        (1, "price_policy"),
        (2, "segment_affinity"),
        (4, "family_weights"),
        (4, "objective_fit"),
    ]:
        if not mask & bit:
            strategies["differentiation"][field] = strategies["cost_leadership"][
                field
            ].copy()
    rows = []
    with ExitStack() as stack:
        interventions(stack, scenario, block)
        section = engine.section_from_state(block, state, h)
        for t in range(1, 11):
            cmds = {team.key: plan("base", t) for team in section.teams}
            cmds[str(seat)] = decisions(scenario, mask, t)
            report = engine.run_round(section, cmds)[str(seat)]
            rows.append(
                dict(
                    scenario=scenario,
                    mask=mask,
                    company=NAMES[seat - 1],
                    round=t,
                    **observe(block, report),
                )
            )
            if abs(mean(r["score"] for r in rows) - rows[-1]["cpi"]) > 1e-8:
                raise ValueError("Cumulative index mismatch")
    return rows


if __name__ == "__main__":
    os.environ.update(W14_WORKLOAD_HOSTS="1", W14_TRAINED_USE="1")
    jobs = [(s, m, i) for s, m in CASES for i in range(1, len(NAMES) + 1)]
    with ProcessPoolExecutor(4) as pool:
        for i, rows in enumerate(pool.map(replay, jobs)):
            if not i:
                writer = csv.DictWriter(sys.stdout, fieldnames=rows[0])
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
