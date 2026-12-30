"""Summarize the full W14 diagnostics CSV from stdin, excluding inherited quarters."""

import csv
import sys
from statistics import mean

from scripts.w14_diagnostics import NAMES, VARIANTS


def reference(case):
    if case.startswith("field_"):
        return case[:-1] + "0"
    if case.startswith("host"):
        return "host"
    return {
        "email_only": "hold",
        "security": "cloud",
        "cloud_premium": "cloud",
        "diff_cost_price": "diff_innovation",
        "diff_no_crm": "no_crm",
    }.get(case, "base")


def summarize(source):
    data = {}
    for row in csv.DictReader(source):
        key = (row["case"], row["company"], int(row["round"]))
        if key in data:
            raise ValueError(f"Duplicate result {key}")
        data[key] = row
    cases = ["base", "sales_preferences", *VARIANTS]
    if len(data) != len(cases) * len(NAMES) * 10:
        raise ValueError("Expected the full set of ten-round results")

    def value(c, name, t, field):
        return float(data[c, name, t][field])

    for case in cases:
        ref = reference(case)
        for name in NAMES:
            scores = []
            for t in range(1, 11):
                scores.append(value(case, name, t, "score"))
                if abs(mean(scores) - value(case, name, t, "cpi")) > 1e-9:
                    raise ValueError(f"Incorrect running mean {case} {name} R{t}")
        changes = [value(case, n, 10, "cpi") - value(ref, n, 10, "cpi") for n in NAMES]

        def delta(field, total=False):
            change = mean(
                value(case, n, t, field) - value(ref, n, t, field)
                for n in NAMES
                for t in range(1, 11)
            )
            return round(change * (10 if total else 1), 5)

        yield dict(
            case=case,
            reference=ref,
            mean_index=round(mean(value(case, n, 10, "cpi") for n in NAMES), 5),
            delta_index=round(mean(changes), 5),
            firms_improved=sum(v > 1e-9 for v in changes),
            **{n: round(v, 5) for n, v in zip(NAMES, changes)},
            **{
                "delta_total_" + f: delta(f, True)
                for f in (
                    "net_usd",
                    "cash_usd",
                    "matched",
                    "wrong",
                    "interruptions",
                    "shipments",
                )
            },
            **{
                "delta_mean_" + f: delta(f)
                for f in (
                    "financial",
                    "customer",
                    "internal",
                    "learning",
                    "trained",
                    "sales_marketing_fit",
                    "sales_marketing_adoption",
                    "finance_fit",
                    "finance_adoption",
                    "ap",
                    "uptime",
                )
            },
        )


if __name__ == "__main__":
    rows = list(summarize(sys.stdin))
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
