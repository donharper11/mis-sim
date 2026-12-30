"""Ten-round competitive field tests against fixed rival decisions."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from statistics import mean
from scripts.w14_diagnostics import opening, plan, STRATEGIES, NAMES
from scripts.w14c_strategy import decisions
from app.transformation import competition

FIELDS = ("cost", "diff", "mixed")
PORTFOLIOS = ("standard", "hold", "supply")
CONTROLS = ("stalled", "erp", "both")


def actions(strategy, portfolio, t):
    base = plan(STRATEGIES[strategy], t)
    if portfolio == "standard" or (t == 1 and portfolio == "supply"):
        return base
    if portfolio == "hold":
        return [a for a in base if "strategy" in a or "objectives" in a]
    if portfolio == "stalled":
        # Buy the reference stack but never test, activate or transfer.
        return [a for a in base if {"strategy", "objectives", "buy"} & a.keys()]
    if portfolio == "erp":
        return base if t == 1 else plan("no_crm", t)
    if portfolio == "both":
        return base + (decisions("supply", 0, t) if t in (2, 5, 6) else [])
    if portfolio != "supply":
        raise ValueError(portfolio)
    return decisions("supply", 0, t)


def run(job):
    field, portfolio, strategy, seat = job
    block, state, h = json.loads(opening(market_rules=True))
    section = competition.section_from_state(block, state, h)
    rows = []
    for t in range(1, 11):
        cmds = {
            f.key: actions(
                (int(f.key) - 1) % 4 if field == "mixed" else int(field == "diff"),
                "standard",
                t,
            )
            for f in section.teams
        }
        cmds[str(seat)] = actions(strategy, portfolio, t)
        r = competition.run_round(section, cmds)[str(seat)]
        rows.append(
            dict(
                field=field,
                portfolio=portfolio,
                strategy=STRATEGIES[strategy],
                company=NAMES[seat - 1],
                round=t,
                score=100 * r["firm_score"],
                cpi=100 * r["cumulative_score"],
                net=r["income_statement"]["net_income"],
                price=100 * r["price_factor"],
                shipped=r["payables"]["sales"]["shipped_milli"] / 1000,
                margin=100 * r["kpis"]["op_margin"],
                **{k: 100 * v for k, v in r["perspectives"].items()},
            )
        )
        assert abs(mean(row["score"] for row in rows) - rows[-1]["cpi"]) < 1e-8
    return rows


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["controls"]):
        raise SystemExit("Optional argument is controls")
    controls = bool(sys.argv[1:])
    jobs = [
        (field, p, i, seat)
        for p in (CONTROLS if controls else PORTFOLIOS)
        for field in (("cost",) if controls else FIELDS)
        for i in range(4)
        for seat in range(1, 7)
    ]
    with ProcessPoolExecutor(8) as pool:
        for i, rows in enumerate(pool.map(run, jobs)):
            if not i:
                w = csv.DictWriter(sys.stdout, fieldnames=rows[0])
                w.writeheader()
            w.writerows(rows)
            sys.stdout.flush()
