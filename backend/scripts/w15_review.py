"""Check W15 round exports and report the teaching benchmark separately from grading."""

import csv
import sys
from collections import defaultdict
from statistics import mean
from math import isclose


def review(records):
    runs = defaultdict(list)
    for r in records:
        runs[r["strategy"], r["stack"], r["case"], r["firm"]].append(r)
    assert len(runs) == 108
    for group in runs.values():
        assert [int(r["period"]) for r in group] == list(range(1, 11))
        for t, r in enumerate(group, 1):
            assert isclose(
                float(r["score"]),
                mean(
                    float(r[k])
                    for k in ("financial", "customer", "internal", "learning")
                ),
                abs_tol=1e-7,
            )
            assert isclose(
                mean(float(x["score"]) for x in group[:t]),
                float(r["cumulative"]),
                abs_tol=1e-7,
            )
            if t < 5 or r["case"] in ("basic", "offline"):
                assert not int(r["cases"]) and not int(r["setups_saved"])
    aligned = []
    for strategy, winner, other in [
        ("cost_leadership", "mes", "crm"),
        ("customer_supplier_intimacy", "crm", "mes"),
    ]:
        firms = sorted({f for st, _, _, f in runs if st == strategy})
        assert len(firms) == 6

        def scores(stack, start, case="full"):
            return [
                mean(
                    float(x["score"])
                    for x in runs[strategy, stack, case, f][start - 1 :]
                )
                for f in firms
            ]

        for stack in (winner, other, "core"):
            for case in (
                ["full"]
                if stack == "core"
                else ["full", "basic", "low_training", "offline"]
            ):
                print(
                    strategy,
                    stack,
                    case,
                    "R1–10 %.3f  R5–10 %.3f"
                    % (mean(scores(stack, 1, case)), mean(scores(stack, 5, case))),
                )
        lead = scores(winner, 1)
        aligned.append(mean(lead))
        gaps = [a - b for a, b in zip(lead, scores(other, 1), strict=True)]
        print(
            "Paired advantage",
            round(mean(gaps), 3),
            "Wins",
            sum(x > 0 for x in gaps),
            "/6",
            "Three-point target",
            mean(gaps) >= 3,
        )
    print("Aligned difference", round(abs(aligned[0] - aligned[1]), 3))


if __name__ == "__main__":
    with open(sys.argv[1]) as source:
        review(csv.DictReader(source))
