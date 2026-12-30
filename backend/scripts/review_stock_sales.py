"""Offline v7 sensitivity review. Never writes a pack, grade, or database.

From backend: PYTHONPATH=. python3 scripts/review_stock_sales.py [--csv PATH]
"""

import argparse
import csv
from copy import deepcopy
from math import isclose
from pathlib import Path
from statistics import mean

from app.simulation.content import load_runtime_pack
from app.transformation import operations, purchasing, receipt_delivery
from app.transformation.catalogue import student_catalogue
from app.transformation.competition import OPENING_COMPANY_NAMES, new_section, run_round
from scripts.e6_calibration import ACTIONS, PACK, STRATEGIES


def require(ok, message):
    if not ok:
        raise ValueError(message)


def agreement(recorded, physical):
    """Bounded quantity agreement, with no credit or penalty for no stock."""
    base = max(recorded, physical)
    return 1 - abs(recorded - physical) / base if base else None


def observe(stock, receipts, sales):
    """Only use the warehouse observation before any correcting journal."""
    before = stock["opening_milli"] + stock["received_milli"] - stock["issued_milli"]
    variance = stock["variance_milli"]
    require(before >= 0 and before + (variance or 0) >= 0, "Negative stock")
    require(
        stock["counted"] == (variance is not None), "Count flag and variance differ"
    )
    require(
        before + (variance or 0) == stock["recorded_milli"],
        "Incorrect stock roll-forward",
    )
    require(
        sum(r["warehouse_milli"] for r in receipts) == stock["received_milli"],
        "Receipt mismatch",
    )
    signed = sum(r["received"] for r in receipts)
    errors = sum(abs(r["warehouse_milli"] - r["received"]) for r in receipts)
    rows = sales["rows"]
    arrivals = [r for r in rows if r["origin"] == stock["period"]]
    ordered = sum(r["ordered_milli"] for r in arrivals)
    sent = sum(r["shipped_milli"] for r in arrivals)
    require(ordered == sales["ordered_milli"], "Carried work counted as new demand")
    due = sales["opening_milli"] + ordered
    require(sum(r["ordered_milli"] for r in rows) == due, "Missing order quantity")
    require(
        sum(r["shipped_milli"] for r in rows)
        == stock["sold_milli"]
        == sales["shipped_milli"],
        "Incorrect shipment total",
    )
    require(len({r["order_id"] for r in rows}) == len(rows), "Duplicate order")
    require(
        all(r["origin"] in (stock["period"] - 1, stock["period"]) for r in rows),
        "Invalid order age",
    )
    require(
        all(
            r["shipped_milli"] + r["open_milli"] + r["cancelled_milli"]
            == r["ordered_milli"]
            for r in rows
        ),
        "Order imbalance",
    )
    complete = sum(r["shipped_milli"] == r["ordered_milli"] for r in arrivals)
    return dict(
        before=before,
        correction=variance,
        accuracy=agreement(before, before + variance) if variance is not None else None,
        receipt_accuracy=max(0, 1 - errors / signed) if signed else None,
        receipt_error=errors,
        new_orders=len(arrivals),
        new_units_milli=ordered,
        units_sent_milli=sent,
        dispatch=sent / ordered if ordered else None,
        complete_orders=complete / len(arrivals) if arrivals else None,
        fill=sales["shipped_milli"] / due if due else None,
    )


def edge_cases():
    empty = dict(
        period=1,
        opening_milli=0,
        received_milli=0,
        issued_milli=0,
        recorded_milli=0,
        sold_milli=0,
        variance_milli=0,
        counted=True,
    )
    sales = dict(rows=[], opening_milli=0, ordered_milli=0, shipped_milli=0)
    result = observe(empty, [], sales)
    require(
        all(
            result[k] is None
            for k in (
                "accuracy",
                "dispatch",
                "complete_orders",
                "receipt_accuracy",
                "fill",
            )
        ),
        "No activity became credit",
    )
    missing = dict(
        empty, counted=False, variance_milli=None, opening_milli=100, recorded_milli=100
    )
    require(
        observe(missing, [], sales)["accuracy"] is None, "Skipped count became credit"
    )
    require(agreement(500, 0) == 0, "Phantom stock disappeared")
    try:
        observe(dict(empty, recorded_milli=1), [], sales)
    except ValueError as exc:
        require(
            str(exc) == "Incorrect stock roll-forward", "Unexpected validation error"
        )
    else:
        raise ValueError("Accepted corrupt closing stock")


def contribution(pack, key, raw):
    if raw is None:
        return None
    spec = pack["kpis"][key]
    group = spec["perspective"]
    total = sum(x["weight"] for x in pack["kpis"].values() if x["perspective"] == group)
    position = (raw - spec["low"]) / (spec["high"] - spec["low"])
    return (
        100
        * pack["perspectives"][group]
        * spec["weight"]
        / total
        * min(1, max(0, position))
    )


def close(section, t, route, count):
    decisions = [*ACTIONS.get(t, []), dict(ap_route=route)]
    if count:
        decisions.append(dict(stock_count="count"))
    overrides = dict.fromkeys(receipt_delivery.BASE_RISK, False)
    overrides["integration"] = None
    return run_round(
        section,
        {team.key: deepcopy(decisions) for team in section.teams},
        {team.key: dict(receipt_conditions=overrides) for team in section.teams},
    )


def controls(healthy, counted, manual):
    for other in (counted, manual):
        for key in (
            "firm",
            "round",
            "demand_by_segment",
            "price",
            "capabilities",
            "live_option_costs",
            "suppliers",
        ):
            require(healthy[key] == other[key], "Uncontrolled change in " + key)
        for key in ("inventory_accuracy", "on_time"):
            require(healthy["kpis"][key] == other["kpis"][key], "Changed proxy " + key)
        for key in (
            "opening_milli",
            "issued_milli",
            "produced_milli",
            "finished_open_milli",
            "received_cents",
        ):
            require(
                healthy["payables"]["stock"][key] == other["payables"]["stock"][key],
                "Different stock input " + key,
            )

        def order_inputs(record):
            return [
                [
                    r[k]
                    for k in (
                        "order_id",
                        "customer",
                        "origin",
                        "price_cents",
                        "ordered_milli",
                    )
                ]
                for r in record["payables"]["sales"]["rows"]
            ]

        require(
            order_inputs(healthy) == order_inputs(other), "Different customer orders"
        )
        for x, y in zip(
            healthy["payables"]["rows"], other["payables"]["rows"], strict=True
        ):
            require(
                all(
                    x[k] == y[k]
                    for k in ("ref", "supplier", "ordered", "received", "accepted")
                ),
                "Different signed receipts",
            )
    ap = healthy["payables"]
    require(
        ap["version"] == 7 and ap["sales"] == counted["payables"]["sales"],
        "Unexpected count effect on sales",
    )
    require(
        not ap["stock"]["counted"] and ap["stock"]["count_cost"] == 0,
        "Unexpected baseline count",
    )
    require(
        observe(ap["stock"], ap["rows"], ap["sales"])["accuracy"] is None,
        "Unobserved accuracy",
    )
    for rec in (counted, manual):
        stock = rec["payables"]["stock"]
        require(
            stock["counted"] and stock["count_cost"] == purchasing.COUNT_COST,
            "Missing count",
        )
        require(
            stock["recorded_milli"] == counted["payables"]["stock"]["recorded_milli"],
            "Different physical stock",
        )
    require(not manual["payables"]["sales"]["connected"], "Manual route was connected")


def experiment(pack, size):
    section = new_section(
        pack,
        [
            dict(key=str(i + 1), name=name, strategy=STRATEGIES[i % len(STRATEGIES)])
            for i, name in enumerate(OPENING_COMPANY_NAMES[:size])
        ],
    )
    for t in range(1, 11):
        # Copy before closing. Count on the continuing path in Q3 and Q7 only.
        with_count = deepcopy(section)
        manual = close(deepcopy(section), t, "manual", True)
        counted = close(with_count, t, "auto", True)
        baseline = close(section, t, "auto", False)
        for key, record in baseline.items():
            controls(record, counted[key], manual[key])
            row = dict(
                firms=size,
                team=key,
                quarter=t,
                connected=record["payables"]["sales"]["connected"],
            )
            for measure in ("inventory_accuracy", "on_time"):
                value = record["kpis"][measure]
                row[measure] = value
                row[measure + "_points"] = contribution(pack, measure, value)
                require(
                    isclose(
                        row[measure + "_points"],
                        record["kpi_indices"][measure]
                        * (2 if measure == "inventory_accuracy" else 5),
                    ),
                    "Unexpected scorecard scale",
                )
            for label, rec in (("auto", counted[key]), ("manual", manual[key])):
                p = rec["payables"]
                result = observe(p["stock"], p["rows"], p["sales"])
                if result["fill"] is not None:
                    require(
                        isclose(result["fill"], rec["kpis"]["fill"]),
                        "Fill disagreement",
                    )
                for field, measure in (
                    ("accuracy", "inventory_accuracy"),
                    ("receipt_accuracy", "inventory_accuracy"),
                    ("dispatch", "on_time"),
                    ("complete_orders", "on_time"),
                    ("fill", "fill"),
                ):
                    result[field + "_points"] = contribution(
                        pack, measure, result[field]
                    )
                row.update({label + "_" + k: v for k, v in result.items()})
            require(
                row["auto_before"] == record["payables"]["stock"]["recorded_milli"],
                "Count changed prior observation",
            )
            if not row["connected"]:
                require(
                    counted[key]["payables"]["stock"]
                    == manual[key]["payables"]["stock"]
                    and counted[key]["payables"]["sales"]
                    == manual[key]["payables"]["sales"],
                    "Negative control failed",
                )
            row["continuing_count"] = t in (3, 7)
            yield row
        if t in (3, 7):
            section = with_count


def summary(rows):
    connected = [r for r in rows if r["connected"]]
    print(
        f'{rows[0]["firms"]} firms, {len(rows)} comparisons, {len(connected)} connected'
    )
    for group, cases in (("all", rows), ("connected", connected)):
        for metric in (
            "inventory_accuracy",
            "on_time",
            "accuracy",
            "receipt_accuracy",
            "dispatch",
            "complete_orders",
            "fill",
        ):
            base = metric in ("inventory_accuracy", "on_time")
            for prefix in ("",) if base else ("auto_", "manual_"):
                k = prefix + metric
                eligible = [r for r in cases if r[k] is not None]
                pts = [r[k + "_points"] for r in eligible]
                if not eligible:
                    print(group, k, "no observations")
                    continue
                print(
                    group,
                    k,
                    len(eligible),
                    f"{mean(r[k] for r in eligible):.3%}",
                    f"{mean(pts):.4f} pts",
                    f"{pts.count(0)} at floor",
                )
    print(
        "Same dispatch and fill in automatic branch",
        sum(
            r["auto_dispatch"] == r["auto_fill"] and r["auto_fill"] is not None
            for r in connected
        ),
    )
    print(
        "Dispatch and fill both higher",
        sum(
            r["auto_dispatch"] > r["manual_dispatch"]
            and r["auto_fill"] > r["manual_fill"]
            for r in connected
            if all(
                r[k] is not None
                for k in (
                    "auto_dispatch",
                    "manual_dispatch",
                    "auto_fill",
                    "manual_fill",
                )
            )
        ),
    )
    for key in ("accuracy", "receipt_accuracy", "dispatch", "complete_orders", "fill"):
        valid = [
            r
            for r in connected
            if r["auto_" + key] is not None and r["manual_" + key] is not None
        ]
        for suffix in ("", "_points"):
            delta = [
                r["auto_" + key + suffix] - r["manual_" + key + suffix] for r in valid
            ]
            if delta:
                print(
                    key + suffix,
                    "valid",
                    len(valid),
                    "matched means",
                    *(
                        round(mean(r[prefix + key + suffix] for r in valid), 5)
                        for prefix in ("auto_", "manual_")
                    ),
                    "mean change",
                    round(mean(delta), 5),
                    "increases",
                    sum(v > 0 for v in delta),
                    "decreases",
                    sum(v < 0 for v in delta),
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    edge_cases()
    pack = operations.configure(
        student_catalogue(load_runtime_pack(PACK)), operations.PEOPLE_PROFILE
    )["competition"]
    rows = []
    for size in (1, 6):
        cases = list(experiment(pack, size))
        summary(cases)
        rows.extend(cases)
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
