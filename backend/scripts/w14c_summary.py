"""Summarize W14C replays from stdin. Money in millions, scores on a 100-point scale."""

import csv
import math
import sys
from statistics import mean

from scripts.w14c_strategy import CASES, NAMES


def attribution(values):
    """Average each factor's marginal effect over all six possible switch orders."""
    if set(values) != set(range(8)):
        raise ValueError("Expected all eight strategy combinations")
    result = {}
    for bit, label in [(1, "pricing"), (2, "affinity"), (4, "alignment")]:
        result[label] = sum(
            (values[mask | bit] - values[mask]) / (6 if mask.bit_count() == 1 else 3)
            for mask in values
            if not mask & bit
        )
    if not math.isclose(sum(result.values()), values[7] - values[0], abs_tol=1e-8):
        raise ValueError("Strategy effects do not reconcile")
    return result


def summarize(source):
    records = {}
    for r in csv.DictReader(source):
        key = (
            r.pop("scenario"),
            int(r.pop("mask")),
            r.pop("company"),
            int(r.pop("round")),
        )
        if key in records:
            raise ValueError(f"Duplicate row {key}")
        values = {k: float(v) for k, v in r.items()}
        if not all(math.isfinite(x) for x in values.values()):
            raise ValueError(f"Invalid measurement {key}")
        records[key] = values
    expected = {(s, m, n, t) for s, m in CASES for n in NAMES for t in range(1, 11)}
    if records.keys() != expected:
        raise ValueError("Expected all ten rounds for every strategy and company")
    for s, m in CASES:
        rows = [records[s, m, n, t] for n in NAMES for t in range(1, 11)]
        result = {"scenario": s, "mask": m}
        for n in NAMES:
            scores = []
            for t in range(1, 11):
                row = records[s, m, n, t]
                scores.append(row["score"])
                if abs(mean(scores) - row["cpi"]) > 1e-8:
                    raise ValueError(f"Invalid cumulative score for {s} {m} {n} R{t}")
            result[n] = mean(scores)
        for k in rows[0]:
            if k == "cpi":
                continue
            if k in (
                "net",
                "revenue",
                "demand",
                "shipped",
                "volume_oem",
                "premium_ess",
                "service_industrial",
                "innovation_ev",
            ):
                result[k] = sum(r[k] for r in rows) / len(NAMES)
            elif k in ("floor_count", "cheap_count", "offers"):
                result[k] = int(sum(r[k] for r in rows))
            else:
                result[k] = mean(r[k] for r in rows)
        yield result


if __name__ == "__main__":
    summaries = list(summarize(sys.stdin))
    writer = csv.DictWriter(
        sys.stdout, fieldnames=list(summaries[0]), lineterminator="\n"
    )
    writer.writeheader()
    for row in summaries:
        writer.writerow(
            {k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()}
        )
    for metric in ("score", "net", "shipped"):
        values = {
            r["mask"]: r[metric] for r in summaries if r["scenario"] == "standard"
        }
        print(metric, attribution(values), file=sys.stderr)
