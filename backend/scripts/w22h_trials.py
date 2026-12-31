"""Run the pinned shadow profile with W22G's immutable decision schedules."""

import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import isclose
from unittest.mock import patch
from scripts import w22g_capture as g, w22_league
from scripts.w22_results import ROOT, read


def replay(item):
    group, job = item
    observed = {}
    original = g.competition.run_round
    seed = g.opening(*([True] * 13))

    def capture(section, plans, *args, **kwargs):
        rows = original(section, plans, *args, **kwargs)
        for r in rows.values():
            v = r["shadow_score"]
            out = v["outcomes"]
            c = out["customers"]
            seg = out["segments"][r["focus_segment"] or "premium_ess"]
            observed[r["firm_name"], r["round"]] = dict(
                pilot=v["score"] * 100,
                running=v["cumulative"] * 100,
                financial_change=25
                * (v["perspectives"]["financial"] - r["perspectives"]["financial"]),
                customer_change=25
                * (v["perspectives"]["customer"] - r["perspectives"]["customer"]),
                **{f"index_{k}": value for k, value in v["financial"].items()},
                retention=c["rate"],
                opportunities=c["offered"] / 1000,
                retained=c["kept"] / 1000,
                repeat_M=c["repeat_cents"] / 1e8,
                launch_margin_M=out["innovation"]["shipment_margin_cents"] / 1e8,
                launch_units=out["innovation"]["kept"] / 1000,
                premium_M=out["innovation"]["premium_cents"] / 1e8,
                segment=r["focus_segment"] or "premium_ess",
                penetration=seg["penetration"],
                contribution_M=seg["contribution_cents"] / 1e8,
                cost=out["cost"]["unit_cost"],
                production_yield=out["cost"]["production_yield"],
            )
        return rows

    def pilot(*args, **kwargs):
        return seed

    with (
        patch.object(g.competition, "run_round", capture),
        patch.object(g.w22ef, "opening", pilot),
        patch.object(g.w22_review, "opening", pilot),
        patch.object(w22_league, "opening", pilot),
    ):
        if group == "league":
            results = w22_league.league(job, commercial=True)
            rows = [
                dict(
                    group=group,
                    field=str(r["field"]),
                    stack=r["app"],
                    choice="prepared",
                    strategy=r["strategy"],
                    firm=r["firm"],
                    period=r["period"],
                    score=r["score"],
                    cumulative=r["cumulative"],
                    profit=r["profit_M"],
                )
                for r in results
            ]
        else:
            rows = g.replay(item)
    for row in rows:
        yield_row = {
            k: row[k]
            for k in (
                "group",
                "field",
                "stack",
                "choice",
                "strategy",
                "firm",
                "period",
                "score",
                "cumulative",
                "profit",
            )
        }
        yield_row.update(observed[row["firm"], row["period"]])
        row.clear()
        row.update(yield_row)
    return rows


def baseline():
    result = g.expected()
    for r in read("w22ad-league.csv"):
        result[
            g.identity(dict(r, group="league", stack=r["app"], choice="prepared"))
        ] = dict(r, profit=r["profit_M"])
    return result


def main():
    refs = baseline()
    jobs = [("league", k) for k in product(range(2), range(6))] + list(g.cases())
    g.opening(*([True] * 13))
    dest = ROOT / "w22h-rounds.csv"
    with ProcessPoolExecutor(12) as pool, dest.with_suffix(".tmp").open("w") as f:
        for i, rows in enumerate(pool.map(replay, jobs)):
            if not i:
                writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
                writer.writeheader()
            for r in rows:
                g.check(r, refs)
                assert isclose(
                    r["pilot"] - r["score"],
                    r["financial_change"] + r["customer_change"],
                    abs_tol=1e-8,
                )
                writer.writerow(r)
            if i % 20 == 0:
                print(i, len(refs), flush=True)
    assert not refs
    dest.with_suffix(".tmp").replace(dest)


if __name__ == "__main__":
    main()
