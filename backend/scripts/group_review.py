"""Paired Quellis v8/v9 multiplayer simulations. Run from backend with PYTHONPATH=."""

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from pathlib import Path
from statistics import mean

from app.simulation.content import load_runtime_pack
from app.transformation import operations, receipt_delivery
from app.transformation.catalogue import student_catalogue
from app.transformation.competition import run_round
from scripts.e6_calibration import PACK, check, close, require
from scripts.review_ap import POLICIES, ROTATIONS
from scripts.review_measures import profile

SIZES = (3, 6, 10)
MODES = POLICIES + ROTATIONS
SCENARIOS = [(mode, service) for mode in MODES for service in ("live", "ai_down")] + [
    ("strict", "feed_down")
]


def ratio(a, b):
    return a / b if b else None


def controls(records):
    """Independent check using the closing queue and every original decision."""
    invoices = [x for record in records for x in record["payables"]["rows"]]
    report = records[-1]["payables"]
    rows = report["rows"]
    outstanding = {x["ref"] for x in report["workforce"]["remaining"]}
    done = set(report["workforce"]["completed"])

    def clean(x):
        return x["amount"] == x["accepted"] and x["billed"] == x["received"]

    def approval(x):
        return x["cleared"] and x["actor"] != "Finance"

    def flag(x):
        return (
            not clean(x)
            and x["actor"] in ("ERP", "AI")
            and x["online"]
            and x["reason"] in ("Below threshold", "Discrepancy")
            and not x["cleared"]
            and (x["observed"] != x["amount"] or x["received"] != x["billed"])
        )

    def wrong(x):
        return approval(x) and not clean(x)

    def safe(x):
        return not wrong(x) and (approval(x) or flag(x) or x["ref"] not in outstanding)

    n = len(rows)
    require(n > 0, "Expected new invoices")
    a = sum(approval(x) for x in rows)
    incorrect = sum(wrong(x) for x in rows)
    straight = a - incorrect
    automated = straight + sum(flag(x) for x in rows)
    exceptions = sum(not clean(x) for x in rows)
    detected = sum(not clean(x) and safe(x) for x in rows)
    protected = sum(safe(x) for x in invoices)
    manual = n * 15 + 32 * exceptions
    required = sum(x["minutes"] for x in rows) + report["delivery"]["retry_minutes"]
    efficiency = max(0, min(1, (manual - required) / (14 * n)))
    rate = sum(x["cleared"] and clean(x) for x in rows) / n
    score = (2 * automated / n + 2 * protected / len(invoices) + efficiency) / 5
    metrics = dict(
        clean=n - exceptions,
        straight=straight,
        exceptions=exceptions,
        detected=detected,
        approvals=a,
        incorrect=incorrect,
        manual_minutes=manual,
        required_minutes=required,
        straight_rate=ratio(straight, n - exceptions),
        detection_rate=ratio(detected, exceptions),
        error_rate=ratio(incorrect, a),
        efficiency=efficiency,
        score=score,
        first_pass=rate,
        automated=automated,
        automation_rate=automated / n,
        safe=protected,
        volume=len(invoices),
        safety_rate=protected / len(invoices),
        pending_incorrect=sum(wrong(x) and x["ref"] in outstanding for x in rows),
        reversed=sum(wrong(x) and x["ref"] in done for x in invoices),
        late_detected=sum(
            not clean(x) and not approval(x) and not flag(x) and x["ref"] in done
            for x in invoices[:-n]
        ),
    )
    require(metrics.keys() == report["controls"].keys(), "Control fields differ")
    for k, v in metrics.items():
        observed = report["controls"][k]
        if v is None:
            require(observed is None, k)
        else:
            check(observed, v, k)
    for key in ("kpis", "kpi_indices"):
        check(records[-1][key]["ap_match"], score, key)
    return metrics


def trial(opening, mode, service):
    # run_round creates a deep working copy and commits to the section passed in.
    # Fork the section handle so each policy gets the identical opening records.
    section = copy(opening)
    conditions = dict.fromkeys(receipt_delivery.BASE_RISK, False)
    conditions.update(
        ai_invoice=service == "ai_down",
        integration="failed" if service == "feed_down" else None,
    )
    actions = {}
    for i, team in enumerate(section.teams):
        policy = (
            POLICIES[(i + ROTATIONS.index(mode)) % 3] if mode in ROTATIONS else mode
        )
        actions[team.key] = [dict(ap_policy=policy)]
    results = run_round(
        section, actions, {key: dict(receipt_conditions=conditions) for key in actions}
    )
    for rank, key in enumerate(
        sorted(
            results, key=lambda k: (-results[k]["firm_score"], -results[k]["share"])
        ),
        1,
    ):
        require(results[key]["rank"] == rank, "Rank differs from total and share")
    return section, results


def experiment(size):
    source = student_catalogue(load_runtime_pack(PACK))
    prior, current = [
        profile(operations.configure(source, v)["competition"], size)
        for v in (operations.MEASURED_PROFILE, operations.CONTROL_PROFILE)
    ]
    for t in range(1, 5):
        close(prior, t, False)
        close(current, t, False)
        for f in current.teams:
            controls(f.records)
    rows = []
    for t in range(5, 11):
        reference = None
        for mode, service in SCENARIOS:
            v8, old = trial(prior, mode, service)
            v9, new = trial(current, mode, service)
            if reference is None:
                reference = new
            if (mode, service) == ("strict", "live"):
                next_old, next_new = v8, v9
            for f in v9.teams:
                k = f.key
                base, r = reference[k], new[k]
                p = r["payables"]
                require(
                    base["demand_by_segment"] == r["demand_by_segment"],
                    "Demand changed across policies",
                )
                if service != "feed_down":
                    require(
                        base["payables"]["sales"] == p["sales"],
                        "AI policy changed sales",
                    )
                    for x, y in zip(base["payables"]["rows"], p["rows"], strict=True):
                        require(
                            all(
                                x[field] == y[field]
                                for field in (
                                    "ref",
                                    "ordered",
                                    "billed",
                                    "received",
                                    "amount",
                                    "accepted",
                                )
                            ),
                            "Input invoice changed",
                        )
                metrics = controls(f.records)
                old_index = max(0, min(1, (metrics["first_pass"] - 0.6) / 0.37))
                rows.append(
                    dict(
                        firms=size,
                        period=t,
                        team=k,
                        company=f.name,
                        strategy=r["strategy"],
                        mode=mode,
                        policy=p["policy"],
                        service=service,
                        invoices=len(p["rows"]),
                        **metrics,
                        ap_v8=3 * old[k]["kpi_indices"]["ap_match"],
                        ap_v9=3 * metrics["score"],
                        points_v8=100 * old[k]["firm_score"],
                        points_v9=100 * r["firm_score"],
                        rank_v8=old[k]["rank"],
                        rank_v9=r["rank"],
                        old_scale_on_v9=3 * old_index,
                    )
                )
        prior, current = next_old, next_new
    return rows


def summarize(rows):
    by_key = {
        (r["firms"], r["period"], r["team"], r["mode"], r["service"]): r for r in rows
    }
    require(
        len(rows) == len(by_key) == sum(SIZES) * 6 * len(SCENARIOS), "Incomplete panel"
    )

    def other(r, mode, service):
        return by_key[r["firms"], r["period"], r["team"], mode, service]

    for r in rows:
        if r["mode"] in ROTATIONS:
            u = other(r, r["policy"], r["service"])
            for k in ("points_v8", "points_v9"):
                check(r[k], u[k], "Unrelated policy changed individual score")
        if r["service"] == "ai_down":
            require(not r["incorrect"], "Incorrect approval despite AI outage")
            check(
                r["score"],
                other(r, "strict", "ai_down")["score"],
                "Residual policy benefit during outage",
            )
        if r["service"] == "feed_down":
            require(r["automated"] == 0, "Unexpected automation during a feed outage")
    for mode in POLICIES:
        live = [r for r in rows if r["mode"] == mode and r["service"] == "live"]
        print(
            mode,
            len(live),
            "quarters",
            {
                k: sum(r[k] for r in live)
                for k in (
                    "invoices",
                    "straight",
                    "incorrect",
                    "detected",
                    "exceptions",
                    "required_minutes",
                )
            },
        )
        print(
            "Mean points",
            *(
                round(mean(r[k] for r in live), 5)
                for k in ("ap_v8", "old_scale_on_v9", "ap_v9")
            ),
        )
        print(
            "Higher than AI outage",
            sum(r["score"] > other(r, mode, "ai_down")["score"] for r in live),
        )
    strict = [r for r in rows if r["mode"] == "strict" and r["service"] == "live"]
    delegated = [other(r, "delegated", "live") for r in strict]
    require(
        sum(x["straight"] for x in delegated) > sum(x["straight"] for x in strict),
        "Delegation has no operational upside",
    )
    require(
        sum(x["incorrect"] for x in delegated) > sum(x["incorrect"] for x in strict),
        "Delegation has no risk",
    )
    for size in SIZES:
        mixed = [
            r
            for r in rows
            if r["mode"] in ROTATIONS and r["service"] == "live" and r["firms"] == size
        ]
        print(
            size,
            "firms, rank changes",
            sum(r["rank_v8"] != r["rank_v9"] for r in mixed),
            "of",
            len(mixed),
            "leader changes",
            sum(r["rank_v9"] == 1 and r["rank_v8"] != 1 for r in mixed),
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows = [r for panel in pool.map(experiment, SIZES) for r in panel]
    summarize(rows)
    if args.csv:
        with args.csv.open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {k: round(v, 10) if type(v) is float else v for k, v in row.items()}
                )


if __name__ == "__main__":
    main()
