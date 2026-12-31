"""Customer Intimacy controls. delay_0 forces an available connector."""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from unittest.mock import patch

from app.transformation import customer_value
from scripts.w16_customers import opening, replay


def trial(job):
    seat, case = job
    job = ("crm", 2, seat, case)
    if case != "standard_shipping":
        return replay(job)
    normal = customer_value.terms

    def standard(*args):
        offers = normal(*args)
        for a in offers:
            if a["customer"].startswith(f"C-{seat}-"):
                a["price_cents"] -= a["service_cents"]
                a["service_cents"] = 0
        return offers

    with patch.object(customer_value, "terms", standard):
        return replay(job)


if __name__ == "__main__":
    opening(True, True, True, True, True, True, True)
    jobs = product(
        range(1, 7),
        ["standard_shipping", "delay_0", *(f"delay_{t}" for t in range(5, 11))],
    )
    with ProcessPoolExecutor(10) as pool:
        for i, rows in enumerate(pool.map(trial, jobs)):
            if not i:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=rows[0], lineterminator="\n"
                )
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
