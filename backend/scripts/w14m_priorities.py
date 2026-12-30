"""Compare the same applications in each company under both strategies."""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product

from scripts.w14e_stacks import NAMES, OBJECTIVE, STRATEGY, run
from scripts.w14l_family import trace


def replay(job):
    stack, i, seat = job
    return run(
        (stack, STRATEGY[i], OBJECTIVE[i], seat),
        operating_returns=True,
        strategic_alignment=True,
        family_priorities=True,
        observe=trace,
    )


if __name__ == "__main__":
    jobs = product(
        ("crm", "mes", "core", "plant", "service"), (0, 2), range(1, len(NAMES) + 1)
    )
    with ProcessPoolExecutor(8) as pool:
        for i, rows in enumerate(pool.map(replay, jobs)):
            if not i:
                writer = csv.DictWriter(sys.stdout, fieldnames=rows[0])
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
