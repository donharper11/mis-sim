"""Move one integration delay through the six deployed quarters for Focus."""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from scripts.w18_trials import trial, opening


def sensitivity(job):
    seat, delay = job
    rows = trial(("scm", 3, seat, True), delay=delay)
    return dict(
        firm=rows[0]["firm"],
        delay=delay,
        cumulative=rows[-1]["cumulative"],
        net_M=sum(r["net_M"] for r in rows),
        revenue_M=sum(r["revenue_M"] for r in rows),
    )


if __name__ == "__main__":
    opening(*([True] * 7), specialists=True)
    with ProcessPoolExecutor(8) as pool:
        for n, row in enumerate(
            pool.map(sensitivity, product(range(1, 7), (0, 5, 6, 7, 8, 9, 10)))
        ):
            if n == 0:
                writer = csv.DictWriter(sys.stdout, fieldnames=row, lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
