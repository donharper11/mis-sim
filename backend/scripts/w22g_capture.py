"""Replay frozen W22 cases and capture raw KPI values for offline rescoring."""

import csv
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import isclose
from unittest.mock import patch
from scripts import w22ef, w22_review
from scripts.w22_results import ROOT, read
from scripts.w22ef import competition, opening


def cases():
    for group in ("E", "F", "controls"):
        for job in w22ef.trials(group):
            yield group, job
    pack, _, _ = json.loads(opening(*([True] * 12)))
    for job in product(range(6), [x["key"] for x in pack["segments"]]):
        yield "rivals", job
    for job in w22_review.jobs():
        if job[2] in (
            "prepared",
            "low_training",
            "no_redesign_rights",
            "single_objective",
        ):
            yield "matrix", job


def replay(item):
    group, job = item
    closed = []
    run_round = competition.run_round

    def capture(s, plans, *args, **kwargs):
        result = run_round(s, plans, *args, **kwargs)
        if s.round_no <= 0:
            return result
        for firm in s.teams:
            if group != "rivals" and firm.key != str(job[-1]):
                continue
            rec = result[firm.key]
            assert set(rec["kpis"]) == set(rec["kpi_indices"]) == set(s.pack["kpis"])
            start = competition._firm_start(firm)
            raw = {
                k: v / start[spec["relative"]] if "relative" in spec else v
                for k, spec in s.pack["kpis"].items()
                for v in [rec["kpis"][k]]
            }
            closed.append(
                dict(
                    strategy=rec["strategy"],
                    firm=firm.name,
                    period=rec["round"],
                    revenue=rec["revenue"],
                    profit=rec["income_statement"]["net_income"],
                    score=rec["firm_score"] * 100,
                    cumulative=rec["cumulative_score"] * 100,
                    **raw,
                    **{"idx_" + k: v for k, v in rec["kpi_indices"].items()},
                )
            )
        return result

    with patch.object(competition, "run_round", capture):
        if group == "rivals":
            rows = w22ef.rivals(job)
        elif group == "matrix":
            rows = w22_review.run(job, commercial=True)
        else:
            rows = w22ef.run(job)
    # Rival output is role-ordered, engine evidence is seat-ordered.
    lookup = {(r["firm"], r["period"]): r for r in rows}
    result = []
    for data in closed:
        row = lookup[data["firm"], data["period"]]
        result.append(
            dict(
                group=group,
                field=row.get("field", ""),
                stack=row.get("stack", row.get("app")),
                choice=row.get("choice", row.get("case")),
                **data,
            )
        )
    return result


def identity(r):
    return (
        r["group"],
        r["field"],
        r["stack"],
        r["choice"],
        r["strategy"],
        r["firm"],
        int(r["period"]),
    )


def expected():
    out = {}
    for group, name in [
        ("E", "w22e-rounds"),
        ("F", "w22f-rounds"),
        ("controls", "w22e-controls"),
        ("rivals", "w22ef-rivals"),
        ("matrix", "w22ad-rounds"),
    ]:
        for r in read(name + ".csv"):
            if group == "matrix" and r["case"] not in (
                "prepared",
                "low_training",
                "no_redesign_rights",
                "single_objective",
            ):
                continue
            st = r.get("strategy", group)
            st = {
                "E": "differentiation",
                "F": "focus_strategy",
                "controls": "differentiation",
            }.get(st, st)
            key = identity(
                dict(
                    group=group,
                    field=r.get("field", ""),
                    stack=r.get("stack", r.get("app")),
                    choice=r.get("choice", r.get("case")),
                    strategy=st,
                    firm=r["firm"],
                    period=r["period"],
                )
            )
            assert key not in out
            out[key] = r
    return out


def check(r, baseline):
    ref = baseline.pop(identity(r))
    for k in ("score", "cumulative", "profit"):
        assert isclose(
            float(r[k]),
            float(ref["net_income" if k == "profit" and "net_income" in ref else k]),
            abs_tol=1e-8,
        ), (identity(r), k)


def main():
    baseline = expected()
    jobs = list(cases())
    opening(*([True] * 10), planning=True, commercial=True)
    path = ROOT / "w22g-evidence.csv.gz"
    with (
        ProcessPoolExecutor(12) as pool,
        gzip.open(path.with_suffix(".tmp"), "wt") as f,
    ):
        for n, rows in enumerate(pool.map(replay, jobs)):
            if not n:
                writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
                writer.writeheader()
            for row in rows:
                check(row, baseline)
                writer.writerow(row)
            if n % 20 == 0:
                print(n, len(baseline), flush=True)
    assert not baseline
    path.with_suffix(".tmp").replace(path)


if __name__ == "__main__":
    main()
