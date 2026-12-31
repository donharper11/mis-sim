"""Verify round scores and decompose strategic differences. Run from backend."""

import csv
import json
from math import isclose
from pathlib import Path
from statistics import mean
from collections import defaultdict
from itertools import chain
from scripts.w22_review import APPS, NAMES, STRATEGY, PAIRS, opening, jobs, additional

ROOT = Path("../docs")
ST = ("Cost Leadership", "Differentiation", "Customer Intimacy", "Focus")
AB = ("MES", "Knowledge", "CRM", "SCM")
P = ("financial", "customer", "internal", "learning")


def read(name):
    with (ROOT / name).open() as f:
        return list(csv.DictReader(f))


def aggregate(prefix="w22"):
    b, _, _ = json.loads(opening(*([True] * 11)))
    spec = b["kpis"]
    weights = {
        k: b["perspectives"][v["perspective"]]
        * v["weight"]
        / sum(
            s["weight"] for s in spec.values() if s["perspective"] == v["perspective"]
        )
        for k, v in spec.items()
    }
    assert isclose(sum(weights.values()), 1)
    trials = defaultdict(list)
    for r in read(prefix + "-rounds.csv"):
        i = STRATEGY.index(r["strategy"])
        case = r["case"]
        j = APPS.index(r["app"]) if r["app"] != "none" else i
        trials[i, j, case, r["firm"]].append(r)
        assert isclose(
            float(r["score"]),
            100 * sum(weights[k] * float(r["idx_" + k]) for k in spec),
            abs_tol=1e-8,
        )
    assert set(trials) == {
        (i, j, c, NAMES[s - 1]) for i, j, c, s in chain(jobs(), additional())
    }
    fields = defaultdict(list)
    for row in read(prefix + "-league.csv"):
        fields[
            int(row["field"]),
            STRATEGY.index(row["strategy"]),
            APPS.index(row["app"]),
            row["firm"],
        ].append(row)
    assert len(fields) == 72
    for group in chain(trials.values(), fields.values()):
        assert [int(r["period"]) for r in group] == list(range(1, 11))
        for n, r in enumerate(group, 1):
            assert isclose(
                float(r["cumulative"]),
                mean(float(x["score"]) for x in group[:n]),
                abs_tol=1e-8,
            )

    def values(i, j, c="prepared", k="score", start=1):
        return [
            mean(float(r[k]) for r in trials[i, j, c, f][start - 1 :]) for f in NAMES
        ]

    def paired(a, b):
        diffs = [x - y for x, y in zip(a, b, strict=True)]
        return [mean(diffs), sum(v > 0 for v in diffs), min(diffs), max(diffs)]

    summary = []
    drivers = []
    matrix = []
    readiness = []
    for i, j in enumerate(PAIRS):
        aligned = values(i, i)
        matrix.append([ST[i], *[mean(values(i, k)) for k in range(4)]])
        for case, alt, base in [
            ("Matched vs comparison", values(i, j), aligned),
            (
                "Matched vs comparison R5–10",
                values(i, j, start=5),
                values(i, i, start=5),
            ),
            (
                "W19 matched vs comparison",
                values(i, j, "w19_pair"),
                values(i, i, "w19_engine"),
            ),
            (
                "Prepared rivals",
                [float(fields[i % 2, i, j, f][-1]["cumulative"]) for f in NAMES],
                [float(fields[i % 2, i, i, f][-1]["cumulative"]) for f in NAMES],
            ),
            ("Planning vs W19", values(i, i, "w19_engine"), aligned),
            (
                "With vs without redesign and rights",
                values(i, i, "no_redesign_rights"),
                aligned,
            ),
            ("80% vs 10% training", values(i, i, "low_training"), aligned),
            (
                "Premium vs standard connection",
                values(i, i, "standard_connector"),
                aligned,
            ),
            ("BI added to specialist", values(i, i, "no_bi"), aligned),
            ("Specialist added to BI", values(i, i, "no_specialist"), aligned),
            ("Decision objective added", values(i, i, "single_objective"), aligned),
            ("Prepared vs ERP and connector", values(i, i, "erp_only"), aligned),
        ]:
            summary.append([ST[i], case, mean(base), mean(alt), *paired(base, alt)])
        for name, other, c in [
            ("Comparison", j, "prepared"),
            ("W19", i, "w19_engine"),
            ("No redesign or rights", i, "no_redesign_rights"),
            ("Low training", i, "low_training"),
            ("CRM", 2, "prepared"),
        ]:
            pts = {
                k: 100
                * weights[k]
                * (
                    mean(values(i, i, k="idx_" + k))
                    - mean(values(i, other, c, "idx_" + k))
                )
                for k in spec
            }
            assert isclose(
                sum(pts.values()),
                mean(aligned) - mean(values(i, other, c)),
                abs_tol=1e-8,
            )
            for k, v in sorted(pts.items(), key=lambda item: -abs(item[1])):
                drivers.append([ST[i], name, spec[k]["perspective"], k, v])
        for t in range(6):
            readiness.append(
                [
                    ST[i],
                    NAMES[t],
                    aligned[t],
                    values(i, j)[t],
                    aligned[t] - values(i, j)[t],
                    values(i, i, "no_redesign_rights")[t],
                    values(i, i, "low_training")[t],
                    values(i, i, "w19_engine")[t],
                    10 * values(i, i, k="net_income")[t],
                ]
            )
    cases = []
    for i, j, c in sorted({k[:3] for k in trials}):

        def avg(k, start=1):
            return mean(values(i, j, c, k, start))

        cases.append(
            [
                ST[i],
                AB[j] if c not in ("no_specialist", "erp_only") else "None",
                c,
                avg("score"),
                avg("score", 5),
                *[
                    avg(k) * 10
                    for k in ("net_income", "revenue", "change_expense", "flex_cost")
                ],
                *[avg(k) for k in P],
                *[
                    100 * avg(k, 5)
                    for k in ("forecast_accuracy", "fill", "on_time", "op_margin")
                ],
                avg("reserve", 5) / 1000,
                avg("seasonal", 5) * 100,
            ]
        )
    return [
        ("Strategy matrix", ["Strategy", *AB], matrix),
        (
            "Paired comparisons",
            [
                "Strategy",
                "Comparison",
                "First",
                "Second",
                "Gap",
                "Wins of 6",
                "Min gap",
                "Max gap",
            ],
            summary,
        ),
        (
            "Firm results",
            [
                "Strategy",
                "Firm",
                "Matched",
                "Comparison",
                "Gap",
                "No redesign or rights",
                "Low training",
                "W19",
                "Matched profit $M",
            ],
            readiness,
        ),
        (
            "Operating results",
            [
                "Strategy",
                "Specialist",
                "Scenario",
                "Index",
                "R5–10 score",
                "Profit $M",
                "Sales $M",
                "Change $M",
                "Flex $M",
                *P,
                "Forecast %",
                "Fill %",
                "On time %",
                "Margin %",
                "Reserve units",
                "Seasonal %",
            ],
            cases,
        ),
        (
            "KPI contributions",
            ["Strategy", "Compared with", "Perspective", "Measure", "Index points"],
            drivers,
        ),
    ]


if __name__ == "__main__":
    for title, cols, rows in aggregate():
        with (ROOT / ("w22-" + title.lower().replace(" ", "-") + ".csv")).open(
            "w"
        ) as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(cols)
            writer.writerows(
                [
                    [round(v, 6) if isinstance(v, float) else v for v in row]
                    for row in rows
                ]
            )
