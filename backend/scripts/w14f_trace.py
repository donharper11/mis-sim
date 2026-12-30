"""Reproduce the W14E comparison and trace each weighted measure to its close."""

import argparse
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from io import StringIO
from itertools import product
from math import isclose

from app.transformation import operations
from app.transformation.company_snapshot import download, snapshot
from app.transformation.score_evidence import audit
from scripts.w14e_stacks import NAMES, OBJECTIVE, STRATEGY, run

CASES = {
    "plant_cost": ("plant", 0),
    "service_intimacy": ("service", 2),
    "core_cost": ("core", 0),
    "core_intimacy": ("core", 2),
    "plant_intimacy": ("plant", 2),
    "service_cost": ("service", 0),
    "reliable_link": ("service", 2),
    "mes_cost": ("mes", 0),
    "crm_intimacy": ("crm", 2),
}
GROUPS = ("financial", "customer", "internal", "learning")


def observe(section, key, r):
    firm = next(f for f in section.teams if f.key == key)
    evidence = audit(section, firm, list(enumerate(firm.records, -3)))
    metrics = {}
    for group in GROUPS:
        total = 0
        for item in evidence["rows"]:
            if item["perspective"] == group:
                name = item["key"]
                metrics["points_" + name] = item["points"]
                metrics["value_" + name] = item["value"]
                total += item["points"]
        if not isclose(
            total,
            100 * r["perspectives"][group] * evidence["weights"][group],
            abs_tol=1e-9,
        ):
            raise ValueError("Perspective did not reconcile")
        metrics["group_" + group] = total
    if not isclose(
        sum(metrics["group_" + k] for k in GROUPS), 100 * r["firm_score"], abs_tol=1e-9
    ):
        raise ValueError("Score did not reconcile")
    sales = r["payables"]["sales"]
    metrics.update({"ledger_" + k: v for k, v in r["income_statement"].items()})
    metrics.update(
        demand=sum(r["demand_by_segment"].values()),
        price_factor=r["price_factor"],
        interruption=sales["interruption"] or "",
        recovered=r["operating_value"]["recovered"],
        reliable=r["operating_value"]["reliable"],
        yield_boost=sum(r["kpi_contributions"]["yield"].values()),
        yield_drift=-0.003 * (r["round"] - 1)
        if r["capabilities"].get("production_execution", 0) < 0.15
        else 0,
        material_per_unit=r["ops"]["material_per_unit"],
        orders=sales["ordered_milli"] / 1000,
        **{"segment_" + k: v for k, v in r["demand_by_segment"].items()},
    )
    if section.pack.get(operations.OPERATING_RETURNS):
        execution = r["capabilities"].get("production_execution", 0)
        metrics["yield_drift"] = -0.003 * (r["round"] - 1) * (1 - execution)
    if not isclose(
        0.88 + metrics["yield_boost"] + metrics["yield_drift"],
        r["kpis"]["yield"],
        abs_tol=1e-9,
    ):
        raise ValueError("Yield attribution did not reconcile")
    for bridge in ("pl", "score"):
        if r["bridges"][bridge]["check"] > 1e-8:
            raise ValueError(f"{bridge} bridge did not reconcile")
    if r["round"] == 10:
        report = snapshot(
            firm.records,
            section_id=1,
            instance_id=1,
            team_id=int(key),
            started_at=None,
            pack_digest="w14f",
            historical=4,
            workforce=True,
            stock=True,
            sales=True,
            people=True,
            control=True,
        )
        content, *_ = download(report, "income_statement")
        actual = [
            (int(row["period"]), row["line"], int(row["amount_cents"]))
            for row in csv.DictReader(StringIO(content.decode()))
        ]
        expected = [
            (rec["round"], k.replace("_", " ").capitalize(), round(v * 1e8))
            for rec in firm.records
            for k, v in rec["income_statement"].items()
            if not isinstance(v, bool)
        ]
        if actual != expected:
            raise ValueError("Income statement export did not reconcile")
    if section.pack.get(operations.STRATEGIC_ALIGNMENT):
        proof = r["market_evidence"]
        metrics.update(
            account_coverage=proof.get("coverage", 0),
            negotiated=proof.get("negotiated", 0),
        )
        for product in ("salesforce", "siemens_mes"):
            match = r["option_meta"].get(product, {}).get("alignment", {})
            metrics[product + "_rate"] = match.get("rate", 0)
            metrics[product + "_blocked"] = match.get("blocked") or ""
    return metrics


def reliable(t, key):
    return {key: {"receipt_conditions": {"integration": None}}} if t >= 6 else {}


def replay(job, operating_returns=False, strategic_alignment=False):
    label, seat = job
    stack, i = CASES[label]
    rows = run(
        (stack, STRATEGY[i], OBJECTIVE[i], seat),
        observe=observe,
        operating_returns=operating_returns or strategic_alignment,
        strategic_alignment=strategic_alignment,
        effects=reliable if label == "reliable_link" else None,
    )
    return [dict(case=label, **r) for r in rows]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--operating-returns", action="store_true")
    parser.add_argument("--strategic-alignment", action="store_true")
    simulate = partial(replay, **vars(parser.parse_args()))
    with ProcessPoolExecutor(8) as pool:
        for i, rows in enumerate(
            pool.map(simulate, product(CASES, range(1, len(NAMES) + 1)))
        ):
            if not i:
                writer = csv.DictWriter(sys.stdout, fieldnames=rows[0])
                writer.writeheader()
            writer.writerows(rows)
            sys.stdout.flush()
