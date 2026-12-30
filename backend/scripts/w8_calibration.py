"""Matched enterprise rollout comparisons. Run with PYTHONPATH=. from backend."""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
from pathlib import Path

from app.simulation.content import load_runtime_pack
from app.transformation import (
    handover,
    implementation,
    operations,
    receipt_delivery,
    score_evidence,
)
from app.transformation.competition import run_round, section_from_state
from app.transformation.implementation_evidence import observe

STRATEGIES = (
    "cost_leadership",
    "differentiation",
    "customer_supplier_intimacy",
    "focus_strategy",
)
MODULES = {
    "orders": "salesforce",
    "receivables": "kingdee",
    "inventory": "kingdee",
    "employees": "workday",
}


def action(key, choice):
    fields = implementation.BOOKS[key].mapped if choice == "test" else ()
    return dict(
        implementation=dict(
            module=key,
            target=MODULES[key],
            choice=choice,
            mapping={f: f for f in fields},
        )
    )


def advance(s, actions=(), failure=None):
    faults = {
        **dict.fromkeys(receipt_delivery.BASE_RISK, False),
        "integration": failure,
    }
    r = run_round(s, {"1": list(actions)}, {"1": {"receipt_conditions": faults}})["1"]
    team = s.teams[0]
    score_evidence.audit(s, team, [(x["round"], x) for x in team.records])
    return observe(r)


def run(args):
    strategy, size, limited = args
    content = load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    ).transformation
    c = operations.configure(
        content,
        operations.CONTROL_PROFILE,
        enterprise=True,
        implementation=1,
        limited=limited,
    )
    specs = [
        dict(
            key=str(i + 1),
            name=f"Firm {i+1}",
            strategy=strategy if not i else STRATEGIES[i % 4],
            objectives=[],
        )
        for i in range(size)
    ]
    state, h = handover.generate(c, specs)
    s = section_from_state(dict(c["competition"], legacy_year=True), state, h)
    advance(s, [dict(buy="kingdee", addons={"automation": 100})])
    advance(s, [dict(buy="salesforce", train=0.2)])
    advance(s, [dict(buy="integration"), dict(ap_parallel="kingdee")])
    advance(
        s,
        [
            dict(ap_transfer="kingdee"),
            dict(buy="workday"),
            dict(
                implementation=dict(
                    module="service",
                    target="integration",
                    choice="activate",
                    mapping={},
                )
            ),
        ],
    )
    advance(s, [dict(buy="knowledge"), dict(buy="collab")])
    advance(s, [action(k, "test") for k in MODULES])
    results = []
    for branch in ["wait", *MODULES, "failed", "offline_orders", "trained", "stack"]:
        fork = deepcopy(s)
        for t in (7, 8):
            decisions = (
                [action(branch, "deploy")] if t == 7 and branch in MODULES else []
            )
            if t == 7 and branch == "offline_orders":
                decisions = [action("orders", "deploy")]
            if t == 7 and branch == "trained":
                decisions = [
                    action("orders", "deploy"),
                    dict(existing_training="salesforce", train=1),
                ]
            if t == 7 and branch == "stack":
                decisions = [action(k, "deploy") for k in MODULES] + [
                    dict(
                        implementation=dict(
                            module="service", target=k, choice="activate", mapping={}
                        )
                    )
                    for k in ("knowledge", "collab")
                ]
            row = advance(
                fork,
                decisions,
                "failed" if branch in ("failed", "offline_orders") and t == 7 else None,
            )
            results.append(
                dict(
                    strategy=strategy, firms=size, limited=limited, branch=branch, **row
                )
            )
    pairs = {(r["branch"], r["round"]): r for r in results}
    for row in results:
        if row["project_cents"] != 150 * row["project_minutes"] or (
            row["round"] == 8 and row["project_minutes"]
        ):
            raise ValueError("Incorrect project fee or replayed project")
    for t in (7, 8):
        waiting = pairs["wait", t]
        orders = pairs["orders", t]
        outage = pairs["offline_orders", t]
        trained = pairs["trained", t]
        if waiting["dispatch_connected"] or not orders["dispatch_connected"]:
            raise ValueError("Order ownership bypassed")
        if outage["dispatch_connected"] != (t == 8) or bool(outage["interrupted"]) != (
            t == 7
        ):
            raise ValueError("Interrupted dispatch or recovery incorrect")
        if not trained["seat_coverage"] > orders["seat_coverage"]:
            raise ValueError("Additional training did not reach deployed seats")
        if (pairs["stack", t]["support_coverage"] < 1) != limited:
            raise ValueError("Unexpected IT pressure under simultaneous rollout")
    return results


def main():
    with ProcessPoolExecutor(max_workers=3) as pool:
        writer = None
        for rows in pool.map(run, product(STRATEGIES, (1, 6), (False, True))):
            if writer is None:
                writer = csv.DictWriter(sys.stdout, fieldnames=rows[0])
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()


if __name__ == "__main__":
    main()
