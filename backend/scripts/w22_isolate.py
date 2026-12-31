"""Research controls only. Remove one commercial mechanism from the same six firms."""

import csv
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from statistics import mean
from unittest.mock import patch

from app.transformation import commercial, customer_value
from scripts.w22_review import APPS, STRATEGY, opening, run
from scripts.w22_results import ROOT, read


def control(job):
    i, j, seat, mode = job
    terms = customer_value.terms

    def ordinary(previous, renewals, *args):
        return terms(previous, dict(renewals, niche={}), *args)

    with ExitStack() as stack:
        if mode in ("A", "D"):
            stack.enter_context(
                patch.object(commercial, "adapt", lambda plan, *args: plan)
            )
        if mode in ("A", "B"):
            stack.enter_context(
                patch.object(commercial, "innovation", lambda *args: {})
            )
        if mode in ("A", "C"):
            stack.enter_context(patch.object(customer_value, "terms", ordinary))
        return run((i, j, "prepared", seat), commercial=True)


def main():
    opening(*([True] * 11), commercial=True)
    jobs = [
        (i, j, seat, mode)
        for mode in "ABCD"
        for i in range(4)
        if mode in "AD" or i == {"B": 1, "C": 3}[mode]
        for j in [2 if mode == "A" else i]
        for seat in range(1, 7)
    ]
    datasets = {p: read(p + "-rounds.csv") for p in ("w22", "w22ad")}
    with (
        ProcessPoolExecutor(10) as pool,
        (ROOT / "w22ad-controls.csv").open("w") as out,
    ):
        for n, ((i, j, seat, mode), trial) in enumerate(
            zip(jobs, pool.map(control, jobs), strict=True)
        ):
            firm = trial[0]["firm"]
            base = [
                r
                for r in datasets["w22" if mode == "A" else "w22ad"]
                if r["strategy"] == STRATEGY[i]
                and r["app"] == APPS[j]
                and r["case"] == "prepared"
                and r["firm"] == firm
            ]
            assert len(base) == 10
            on, off = (trial, base) if mode == "A" else (base, trial)
            result = dict(package=mode, strategy=STRATEGY[i], app=APPS[j], firm=firm)
            for k in (
                "score",
                "forecast_accuracy",
                "on_time",
                "fill",
                "nps",
                "churn",
                "revenue",
                "net_income",
                "orders",
                "target_kept",
                "target_contribution",
            ):
                if k not in base[0]:
                    result[k] = ""
                    continue
                fn = (
                    sum
                    if k
                    in (
                        "revenue",
                        "net_income",
                        "orders",
                        "target_kept",
                        "target_contribution",
                    )
                    else mean
                )
                result[k] = round(
                    fn(float(a[k]) - float(b[k]) for a, b in zip(on, off, strict=True)),
                    8,
                )
            if not n:
                writer = csv.DictWriter(out, fieldnames=result, lineterminator="\n")
                writer.writeheader()
            writer.writerow(result)


if __name__ == "__main__":
    main()
