"""Check matched controls and summarize ten-round firm outcomes from W19 trials."""

import csv
import sys
from collections import defaultdict
from statistics import mean
from math import isclose

from scripts.w19_trials import jobs, STRATEGY, NAMES

FIELDS = ("strategy", "stack", "target", "premium", "recovery", "condition")
PERSPECTIVES = ("financial", "customer", "internal", "learning")


def review(rows):
    trials = defaultdict(list)
    for row in rows:
        key = tuple(row[f] for f in FIELDS)
        trials[key + (row["firm"],)].append(row)
    expected = {
        (
            STRATEGY[i],
            stack,
            target or "",
            str(premium),
            str(recovery),
            condition,
            NAMES[seat - 1],
        )
        for stack, i, seat, target, premium, recovery, condition in jobs()
    }
    assert set(trials) == expected, "missing or mislabeled trial"
    scenarios = defaultdict(list)
    for key, group in trials.items():
        assert [int(r["period"]) for r in group] == list(range(1, 11))
        scores = []
        for row in group:
            scores.append(float(row["score"]))
            assert isclose(
                scores[-1], mean(float(row[k]) for k in PERSPECTIVES), abs_tol=1e-8
            )
            assert isclose(mean(scores), float(row["cumulative"]), abs_tol=1e-8)
            if int(row["period"]) < 6:
                assert not float(row["spot_assurance_M"])
            if (
                key[3] != "True"
                or key[4] != "True"
                or key[5] in ("failed", "available")
            ):
                assert not int(row["retries"])
        if key[5] in ("failed", "available") and key[4] == "True":
            control = trials[key[:4] + ("False",) + key[5:]]
            for actual, baseline in zip(group, control, strict=True):
                assert dict(actual, recovery="False") == baseline
        scenarios[key[:-1]].extend(group)
    for key, group in sorted(scenarios.items()):
        assert len(group) == 60
        results = {
            k: mean(float(r[k]) for r in group) for k in ("score", *PERSPECTIVES)
        }
        for field in (
            "net_M",
            "revenue_M",
            "spot_assurance_M",
            "flex_M",
            "carry_M",
            "buffer_milli",
            "retries",
        ):
            results[field] = sum(float(r[field]) for r in group) / 6
        due = sum(int(r["target_due"]) for r in group)
        if due:
            results["target_fill"] = sum(int(r["target_shipped"]) for r in group) / due
        else:
            results["target_fill"] = None
        yield dict(
            zip(FIELDS, key, strict=True),
            **{k: round(v, 6) if v is not None else None for k, v in results.items()},
        )


if __name__ == "__main__":
    with open(sys.argv[1]) as source:
        summary = list(review(csv.DictReader(source)))
    writer = csv.DictWriter(sys.stdout, fieldnames=summary[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(summary)
