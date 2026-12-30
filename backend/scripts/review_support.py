"""Reproduce the staffing exercise. Run from backend with PYTHONPATH=."""

import csv
import sys

from app.simulation.content import load_runtime_pack
from app.transformation import operations, receipt_delivery
from app.transformation.competition import new_section, run_round
from scripts.e6_calibration import PACK


def simulate(content, size, limited):
    pack = operations.configure(content, operations.CONTROL_PROFILE, limited=limited)[
        "competition"
    ]
    teams = [
        dict(key=str(i), name=str(i), strategy="cost_leadership") for i in range(size)
    ]
    section = new_section(pack, teams)
    clear = dict.fromkeys(receipt_delivery.BASE_RISK, False)
    effects = {
        team["key"]: dict(receipt_conditions=dict(clear, integration=None))
        for team in teams
    }
    for quarter in range(1, 11):
        decisions = {}
        for i in range(size):
            if quarter == 1:
                decisions[str(i)] = [
                    dict(buy=k, rollout="role", cutover="phased", train=1.0)
                    for k in ("knowledge", "kingdee", "collab")
                ]
            elif quarter == 4 and i % 2:
                decisions[str(i)] = [dict(hire="support")]
        results = run_round(section, decisions, effects)
        for key, record in results.items():
            yield [
                size,
                "limited" if limited else "standard",
                quarter,
                key,
                int(key) % 2 if quarter >= 4 else 0,
                record["support_need"],
                record["support_hours"],
                record["units"]["finance"]["adoption"],
                record["budget_left"],
                record["firm_score"],
            ]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "firms",
            "scenario",
            "round",
            "team",
            "support_hires",
            "required_hours",
            "available_hours",
            "finance_adoption",
            "remaining_budget_m",
            "firm_score",
        ]
    )
    content = load_runtime_pack(PACK).transformation
    for size in (3, 6, 10):
        for limited in (False, True):
            writer.writerows(simulate(content, size, limited))
