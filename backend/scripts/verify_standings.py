"""Run from backend with python -m scripts.verify_standings > standings.csv."""

import csv
import json
import sys
from statistics import mean
from app.simulation.content import load_runtime_pack
from app.transformation import operations, handover
from app.transformation.competition import (
    run_round,
    section_from_state,
    section_to_state,
)
from scripts.w11_pilot import PORTFOLIOS, decide, PACK
from app.transformation.competition_present import build_competition_view
from app.services.grading import _firm_grade
from types import SimpleNamespace as NS


def verify():
    names = [
        "Ampfield Energy",
        "Cellmark Power",
        "Northstar Cell Works",
        "Kestrel Batteries",
        "Helio Storage",
        "Brimstone Cells",
    ]
    teams = [NS(id=i + 1, name=n) for i, n in enumerate(names)]
    out = []
    for case in ["prepared", "hold", "neglect"]:
        c = operations.configure(
            load_runtime_pack(PACK).transformation,
            operations.CONTROL_PROFILE,
            enterprise=True,
            implementation=4,
            limited=False,
        )
        seats = {str(i + 1): p for i, p in enumerate(PORTFOLIOS)}
        specs = [
            dict(
                key=k, name=names[int(k) - 1], strategy=PORTFOLIOS[p][0], objectives=[]
            )
            for k, p in seats.items()
        ]
        state, h = handover.generate(c, specs)
        c.update(
            _legacy_records=h,
            _opening_state=state,
            competition=dict(c["competition"], legacy_year=True),
        )
        s = section_from_state(c["competition"], state, h)
        rows = []
        for t in range(1, 11):
            cmds = {
                f.key: decide(
                    seats[f.key],
                    case,
                    t,
                    f.records[-1] if t > 1 else None,
                    "hold" if case == "hold" else "base",
                )[0]
                for f in s.teams
            }
            reports = run_round(s, cmds)
            rows.append(
                NS(
                    round=t,
                    results={k: dict(record=r) for k, r in reports.items()},
                    state=dict(competition=section_to_state(s)),
                )
            )
            avg = {
                k: mean(row.results[k]["record"]["firm_score"] for row in rows)
                for k in seats
            }
            order = sorted(seats, key=lambda k: (-avg[k], -reports[k]["share"]))
            for team in teams:
                k = str(team.id)
                r = reports[k]
                v = build_competition_view(
                    c,
                    teams=teams,
                    current_team=team,
                    rows=rows,
                    prior=rows[-1],
                    round_number=min(t + 1, 10),
                    commands=[],
                    strategies_by_id={},
                    strategy_labels={},
                    pending_strategy=r["strategy"],
                    pending_objectives=[],
                    completed=t == 10,
                )
                assert abs(r["cumulative_score"] - avg[k]) < 1e-12
                b = next(x for x in v["industry_board"] if x["key"] == k)
                assert (
                    b["rank"] == v["latest"]["rank"] == r["rank"]
                    and b["firm_score"] == v["latest"]["firm_score"] == r["firm_score"]
                )
                assert (
                    b["rank"] == order.index(k) + 1
                    and abs(b["cumulative_score"] - avg[k]) < 1e-12
                    and abs(v["latest"]["cumulative_score"] - avg[k]) < 1e-12
                )
                results = [dict(transformation=row.results[k]) for row in rows]
                assert (
                    abs(_firm_grade(results, "average")[0] - avg[k]) < 1e-10
                    and _firm_grade(results, "final")[0] == r["firm_score"]
                )
                out.append(
                    dict(
                        scenario=case,
                        company=team.name,
                        policy=seats[k],
                        strategy=r["strategy"],
                        round=t,
                        score=round(r["firm_score"] * 100, 5),
                        round_rank=r["round_rank"],
                        overall_rank=r["rank"],
                        running_mean=round(avg[k] * 100, 5),
                        mean_rank=order.index(k) + 1,
                        net_USD=round(r["income_statement"]["net_income"] * 1e6, 2),
                        orders=r["implementations"]["books"]["orders"]["owner"],
                        decisions=json.dumps(cmds[k]),
                    )
                )
    return out


if __name__ == "__main__":
    rows = verify()
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
