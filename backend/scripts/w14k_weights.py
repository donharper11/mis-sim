"""Isolated sensitivity test. Keep W14J full-fit potential fixed at 2x."""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from unittest.mock import patch

from app.transformation import strategic_alignment as rules
from scripts.w14f_trace import CASES, NAMES, replay

original_match = rules.match
original_apply = rules.apply


def eligible(pack, firm, product, family_fit, t, delivery):
    result = original_match(pack, firm, product, family_fit, t, delivery)
    if result is None and pack["options"][product].get("objective_fit"):
        # A mismatch earns the operational share only. Untagged products
        # such as the shared ERP keep their original use.
        return dict(rate=0, blocked=None, gains={}, account_use={})
    return result


def blend(strategic, match, cap, adopted, configured):
    if strategic == 0.5:
        return original_apply(match, cap, adopted, configured)
    own = min(adopted, configured)
    ordinary = adopted - own + 2 * (1 - strategic) * own
    aligned = 2 * strategic * own * match["rate"]
    if cap in ("customer_360", "sales_pipeline"):
        match["account_use"][cap] = min(1, aligned)
    extra = min(1 - ordinary, aligned)
    if extra > 0:
        match["gains"][cap] = extra
    return ordinary + extra


def simulate(job):
    percent, case, seat = job

    def apply(*args):
        return blend(percent / 100, *args)

    with patch.object(rules, "match", eligible), patch.object(rules, "apply", apply):
        rows = replay((case, seat), strategic_alignment=True)
    return [dict(strategic_pct=percent, **row) for row in rows]


if __name__ == "__main__":
    with ProcessPoolExecutor(10) as pool:
        for i, rows in enumerate(
            pool.map(simulate, product((50, 60, 70), CASES, range(1, len(NAMES) + 1)))
        ):
            if not i:
                writer = csv.DictWriter(sys.stdout, fieldnames=rows[0])
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
