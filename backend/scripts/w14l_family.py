"""Isolate family matching in W14J. Never change a saved section."""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from unittest.mock import patch

from scripts.w14e_stacks import NAMES, OBJECTIVE, STRATEGY, competition, run
from scripts.w14f_trace import observe, reliable

original = competition._option_strategy_fit
families = {STRATEGY[0]: "ops", STRATEGY[2]: "customer"}


def membership(pack, firm, option):
    wanted = families.get(firm.strategy)
    if (
        wanted
        and option.family_mix.get("customer", 0) + option.family_mix.get("ops", 0) == 1
        and max(option.family_mix.values()) == 1
    ):
        return float(option.family_mix.get(wanted, 0) == 1)
    return original(pack, firm, option)


combine = competition._combined_option_multiplier


def penalize(pack, firm, option, objective_mult, round_no):
    mult, fit = combine(pack, firm, option, objective_mult, round_no)
    if (
        fit == 0
        and firm.strategy in families
        and round_no > firm.strategy_disruption_until
    ):
        # Stress test only. Replace the existing 0.80 coefficient for a pure mismatch.
        if option.family_mix.get("ops") == 1 or option.family_mix.get("customer") == 1:
            mult = 0.50 * objective_mult
    return mult, fit


def trace(section, key, r):
    metrics = observe(section, key, r)
    for option in ("salesforce", "siemens_mes"):
        m = r["option_meta"].get(option, {})
        for k in ("strategy_fit", "combined_mult"):
            metrics[option + "_" + k] = m.get(k, "")
    return metrics


def replay_case(args):
    rule, stack, i, seat = args
    with (
        patch.object(
            competition,
            "_option_strategy_fit",
            membership if rule != "current" else original,
        ),
        patch.object(
            competition,
            "_combined_option_multiplier",
            penalize if rule == "penalty" else combine,
        ),
    ):
        rows = run(
            (stack, STRATEGY[i], OBJECTIVE[i], seat),
            operating_returns=True,
            strategic_alignment=True,
            observe=trace,
            effects=reliable if rule == "connected" else None,
        )
    return [dict(rule=rule, **r) for r in rows]


if __name__ == "__main__":
    jobs = product(
        ("current", "binary", "penalty", "connected"),
        ("crm", "mes", "core"),
        (0, 2),
        range(1, len(NAMES) + 1),
    )
    with ProcessPoolExecutor(10) as pool:
        for i, rows in enumerate(pool.map(replay_case, jobs)):
            if not i:
                writer = csv.DictWriter(sys.stdout, fieldnames=rows[0])
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
