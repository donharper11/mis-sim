"""Validate matched replays and compare final ten-round results to each firm's integrated ERP."""

import csv
import json
import math
import sys
from statistics import mean

from scripts.w14e_stacks import NAMES, OBJECTIVE, STRATEGY, jobs, technology


def summarize(previous, native):
    expected = {
        (stack, s, o, NAMES[i - 1], t)
        for stack, s, o, i in jobs()
        for t in range(1, 11)
    }
    for version, source in [("previous", previous), ("native", native)]:
        data = {}
        for row in csv.DictReader(source):
            key = (
                row.pop("stack"),
                row.pop("strategy"),
                row.pop("objective"),
                row.pop("company"),
                int(row.pop("round")),
            )
            if key in data:
                raise ValueError(f"Duplicate observation {key}")
            if row.pop("technology") != json_actions(key[0], key[-1]):
                raise ValueError(f"Technology differs from plan {key}")
            data[key] = {k: float(v) for k, v in row.items()}
            if not all(map(math.isfinite, data[key].values())):
                raise ValueError(f"Nonfinite metric {key}")
        if data.keys() != expected:
            raise ValueError(
                "Expected all firms and rounds for all matched comparisons"
            )
        for stack, s, o in dict.fromkeys(j[:3] for j in jobs()):
            matched = OBJECTIVE[STRATEGY.index(s)] == o
            result = dict(
                version=version, stack=stack, strategy=s, objective=o, aligned=matched
            )
            group = []
            for n in NAMES:
                scores = []
                for t in range(1, 11):
                    r = data[stack, s, o, n, t]
                    group.append(r)
                    scores.append(r["score"])
                    if abs(mean(scores) - r["cpi"]) > 1e-8:
                        raise ValueError(
                            f"Invalid cumulative score {stack} {s} {o} {n} {t}"
                        )
                result[n] = mean(scores)
            result["score"] = mean(result[n] for n in NAMES)
            ref = "erp_only" if matched else "core"
            gains = [result[n] - data[ref, s, o, n, 10]["cpi"] for n in NAMES]
            result.update(
                reference=ref,
                delta_score=mean(gains),
                wins=sum(g > 1e-8 for g in gains),
            )
            for key in ("net", "connected", "shipments", "returned", "matched"):
                result[key] = sum(r[key] for r in group) / len(NAMES)
            result["ending_budget"] = mean(
                data[stack, s, o, n, 10]["budget"] for n in NAMES
            )
            for key in ("financial", "customer", "internal", "learning"):
                result[key] = mean(r[key] for r in group)
            for key in group[0]:
                if key not in result and key not in ("budget", "cpi"):
                    result["late_" + key] = mean(
                        data[stack, s, o, n, t][key]
                        for n in NAMES
                        for t in range(6, 11)
                    )
            yield {
                k: round(v, 6) if isinstance(v, float) else v for k, v in result.items()
            }


def json_actions(stack, t):
    return json.dumps(technology(stack, t), sort_keys=True)


if __name__ == "__main__":
    with (
        open(sys.argv[1], newline="") as before,
        open(sys.argv[2], newline="") as after,
    ):
        result = list(summarize(before, after))
    writer = csv.DictWriter(sys.stdout, fieldnames=result[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(result)
