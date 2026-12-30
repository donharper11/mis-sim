"""Check and aggregate the field and control CSVs passed on the command line."""

import csv
import math
import sys
from itertools import product
from statistics import mean

from scripts.w14d_market import FIELDS, PORTFOLIOS, CONTROLS, NAMES, STRATEGIES


def summarize(rows):
    data = {}
    for row in rows:
        key = (
            row["field"],
            row["portfolio"],
            row["strategy"],
            row["company"],
            int(row["round"]),
        )
        if key in data:
            raise ValueError(f"Duplicate observation {key}")
        data[key] = {
            k: float(v)
            for k, v in row.items()
            if k not in ("field", "portfolio", "strategy", "company", "round")
        }
        if not all(map(math.isfinite, data[key].values())):
            raise ValueError(f"Nonfinite result {key}")
    cases = list(product(FIELDS, PORTFOLIOS, STRATEGIES)) + list(
        product(["cost"], CONTROLS, STRATEGIES)
    )
    expected = {(*case, n, t) for case in cases for n in NAMES for t in range(1, 11)}
    if data.keys() != expected:
        raise ValueError(
            "Expected ten rounds for every field, portfolio, strategy and seat"
        )
    for f, p, s in cases:
        results = dict(field=f, portfolio=p, strategy=s)
        group = []
        for n in NAMES:
            scores = []
            for t in range(1, 11):
                row = data[f, p, s, n, t]
                scores.append(row["score"])
                if abs(mean(scores) - row["cpi"]) > 1e-8:
                    raise ValueError(
                        f"Invalid cumulative index for {f} {p} {s} {n} R{t}"
                    )
                group.append(row)
            results[n] = mean(scores)
        for k in (
            "score",
            "net",
            "shipped",
            "margin",
            "price",
            "financial",
            "customer",
            "internal",
            "learning",
        ):
            results[k] = mean(r[k] for r in group) * (
                10 if k in ("net", "shipped") else 1
            )
        results["wins"] = sum(
            data[f, p, s, n, 10]["cpi"]
            == max(data[f, p, a, n, 10]["cpi"] for a in STRATEGIES)
            for n in NAMES
        )
        yield {
            k: round(v, 6) if isinstance(v, float) else v for k, v in results.items()
        }


if __name__ == "__main__":
    rows = []
    for path in sys.argv[1:]:
        with open(path, newline="") as file:
            rows.extend(csv.DictReader(file))
    results = list(summarize(rows))
    out = csv.DictWriter(sys.stdout, fieldnames=results[0], lineterminator="\n")
    out.writeheader()
    out.writerows(results)
