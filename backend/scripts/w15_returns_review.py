"""Validate W15A against the W15 benchmark and decompose net sales."""

import csv
from math import isclose
from pathlib import Path
from statistics import mean

from scripts.w15_returns import CASES, NAMES

DOCS = Path(__file__).resolve().parents[2] / "docs"


def read(name):
    with (DOCS / name).open() as f:
        return list(csv.DictReader(f))


def review():
    export = read("w15a-returns.csv")
    rows = {
        (r["case"], r["firm"], int(r["period"])): {
            k: float(v) for k, v in r.items() if k not in ("case", "firm")
        }
        for r in export
    }
    assert len(rows) == len(export) == len(CASES) * len(NAMES) * 10
    for r in read("w15-rounds.csv"):
        if r["strategy"] != "customer_supplier_intimacy" or r["case"] != "full":
            continue
        x = rows[r["stack"], r["firm"], int(r["period"])]
        for new, old in [
            ("net_income", "net_M"),
            ("revenue", "revenue_M"),
            ("index", "cumulative"),
            ("score", "score"),
            ("churn", "churn"),
        ]:
            assert isclose(x[new], float(r[old]), abs_tol=1e-8)
    for firm in NAMES:
        for t in range(1, 11):
            assert rows["crm", firm, t] == rows["delay_8", firm, t]
            assert rows["mes", firm, t] == rows["mes_link", firm, t]
    print(
        "Case, cumulative index, 10-round net, active net, active sales, active margin %, CRM sales difference from volume and price/mix"
    )
    for case in CASES:
        v = p = 0
        active = []
        profits = []
        for firm in NAMES:
            run = [rows[case, firm, t] for t in range(1, 11)]
            profits.append(sum(x["net_income"] for x in run))
            assert isclose(mean(x["score"] for x in run), run[-1]["index"])
            for t, a in enumerate(run[4:], 5):
                active.append(a)
                b = rows["crm", firm, t]
                x, y = (r["shipped"] - r["returned"] for r in (a, b))
                dv = (y - x) * (a["revenue"] / x + b["revenue"] / y) / 2
                dp = (x + y) * (b["revenue"] / y - a["revenue"] / x) / 2
                assert isclose(dv + dp, b["revenue"] - a["revenue"], abs_tol=1e-8)
                v += dv
                p += dp
        values = (
            mean(rows[case, f, 10]["index"] for f in NAMES),
            mean(profits),
            6 * mean(r["net_income"] for r in active),
            6 * mean(r["revenue"] for r in active),
            100 * mean(r["op_margin"] for r in active),
            v / len(NAMES),
            p / len(NAMES),
        )
        print(case, *(round(value, 4) for value in values))


if __name__ == "__main__":
    review()
