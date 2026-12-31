"""Rotate six prepared competitors through all starting positions in two fields."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import isclose
from statistics import mean
from scripts.w22_review import (
    APPS,
    NAMES,
    STRATEGY,
    PAIRS,
    commands,
    competition,
    opening,
)


def league(job, *, commercial=False):
    field, shift = job
    roles = [(i, i) for i in range(4)] + [(i, PAIRS[i]) for i in (field, field + 2)]
    section = competition.section_from_state(
        *json.loads(opening(*([True] * 11), commercial=commercial))
    )
    seats = {
        str((position + shift) % 6 + 1): pair for position, pair in enumerate(roles)
    }
    out = []
    for t in range(1, 11):
        rows = competition.run_round(
            section, {k: commands(i, j, "prepared", t) for k, (i, j) in seats.items()}
        )
        for k, (i, j) in seats.items():
            r = rows[k]
            assert abs(r["trial_balance_sum"]) < 1e-6
            assert all(
                abs(x["residual"]) < 1e-8
                for x in r["bridges"]["share"]["segments"].values()
            )
            assert isclose(
                r["firm_score"], mean(r["perspectives"].values()), abs_tol=1e-9
            )
            out.append(
                dict(
                    field=field,
                    shift=shift,
                    firm=NAMES[int(k) - 1],
                    strategy=STRATEGY[i],
                    app=APPS[j],
                    period=t,
                    score=100 * r["firm_score"],
                    cumulative=100 * r["cumulative_score"],
                    profit_M=r["income_statement"]["net_income"],
                )
            )
            assert isclose(
                out[-1]["cumulative"],
                mean(x["score"] for x in out if x["firm"] == out[-1]["firm"]),
                abs_tol=1e-9,
            )
    return out


if __name__ == "__main__":
    opening(*([True] * 11))
    with ProcessPoolExecutor(4) as pool:
        for n, rows in enumerate(pool.map(league, product((0, 1), range(6)))):
            if not n:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=rows[0], lineterminator="\n"
                )
                writer.writeheader()
            writer.writerows(rows)
