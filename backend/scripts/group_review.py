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


def controls(p, *, tapered=True):
    """Reference calculation using signed quantities, amounts and actual workflow decisions."""
    rows = p["rows"]
    automatic = [x for x in rows if x["actor"] in ("AI", "ERP") and x["cleared"]]

    def clean(x):
        return x["received"] == x["billed"] and x["accepted"] == x["amount"]

    count = len(rows)
    n = sum(clean(x) for x in rows)
    straight = sum(clean(x) for x in automatic)
    incorrect = len(automatic) - straight
    exceptions = count - n
    detected = sum(
        not clean(x)
        and not x["cleared"]
        and x["online"]
        and x["reason"] != "Receipt unavailable"
        and (x["observed"] != x["amount"] or x["received"] != x["billed"])
        for x in rows
    )
    manual = n * 15 + (count - n) * 47
    minutes = sum(x["minutes"] for x in rows) + p["delivery"]["retry_minutes"]
    saved = ratio(manual - minutes, 14 * count)
    efficiency = min(1, max(0, saved)) if saved is not None else None
    success = ratio(straight, n)
    detection = ratio(detected, exceptions)
    weight = min(40, 8 * exceptions) if tapered else 40
    components = [
        (weight, value)
        for weight, value in ((40, success), (weight, detection), (20, efficiency))
        if value is not None
    ]
    score = ratio(sum(w * x for w, x in components), sum(w for w, _ in components))
    return dict(
        clean=n,
        straight=straight,
        exceptions=exceptions,
        detected=detected,
        approvals=len(automatic),
        incorrect=incorrect,
        manual_minutes=manual,
        required_minutes=minutes,
        straight_rate=success,
        detection_rate=detection,
        error_rate=ratio(incorrect, len(automatic)),
        efficiency=efficiency,
        score=score,
        first_pass=ratio(sum(x["cleared"] and clean(x) for x in rows), count),
    )


def compare(old, new):
    """One student's operating history should be identical except for scoring."""
    p, q = old["payables"], new["payables"]
    require(
        "controls" not in p and {k: v for k, v in q.items() if k != "controls"} == p,
        "Invoice, stock, workforce or sales records changed",
    )
    for k in (
        "firm",
        "round",
        "demand_by_segment",
        "share",
        "suppliers",
        "ops",
        "units",
        "capabilities",
        "balance_sheet",
        "ledger_entries",
        "income_statement",
        "cash_flow",
        "outlook",
    ):
        require(old[k] == new[k], f"Operating results differ for {k}")
    for k in old["kpis"]:
        if k != "ap_match":
            check(old["kpis"][k], new["kpis"][k], k)
            check(old["kpi_indices"][k], new["kpi_indices"][k], k + " index")
    evidence = controls(p)
    for k, v in evidence.items():
        observed = q["controls"][k]
        if v is None or observed is None:
            require(v is observed, f"Undefined rate differs for {k}")
        else:
            check(observed, v, f"Control mismatch for {k}")
    check(old["kpis"]["ap_match"], evidence["first_pass"], "v8 first-pass rate")
    prior = min(1, max(0, (evidence["first_pass"] - 0.6) / 0.37))
    check(old["kpi_indices"]["ap_match"], prior, "v8 AP index")
    score = evidence["score"]
    check(new["kpis"]["ap_match"], score, "v9 raw AP score")
    check(new["kpi_indices"]["ap_match"], score, "v9 AP index")
    for group, value in old["perspectives"].items():
        delta = 0.12 * (score - prior) if group == "internal" else 0
        check(new["perspectives"][group], value + delta, "Perspective " + group)
    check(
        new["firm_score"],
        old["firm_score"] + 0.03 * (score - prior),
        "Unexpected score effect",
    )
    return evidence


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
        profile(operations.configure(source, version)["competition"], size)
        for version in (operations.MEASURED_PROFILE, operations.CONTROL_PROFILE)
    ]
    for t in range(1, 5):
        old, new = close(prior, t, False), close(current, t, False)
        for k in old:
            compare(old[k], new[k])
    rows = []
    for t in range(5, 11):
        reference = None
        for mode, service in SCENARIOS:
            v8, old = trial(prior, mode, service)
            v9, new = trial(current, mode, service)
            if reference is None:
                reference = old
            if (mode, service) == ("strict", "live"):
                next_old, next_new = v8, v9
            batch = []
            for k, r in new.items():
                base = reference[k]
                require(
                    base["demand_by_segment"] == r["demand_by_segment"],
                    "Demand changed across trials",
                )
                if service != "feed_down":
                    require(
                        base["payables"]["sales"] == r["payables"]["sales"],
                        "Sales changed across AI trials",
                    )
                    for x, y in zip(
                        base["payables"]["rows"], r["payables"]["rows"], strict=True
                    ):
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
                metrics = compare(old[k], r)
                p = r["payables"]
                fixed = controls(p, tapered=False)["score"]
                weight = min(40, 8 * metrics["exceptions"])
                full = weight + 20 + 40 * bool(metrics["clean"])
                batch.append(
                    dict(
                        firms=size,
                        period=t,
                        team=k,
                        company=r["firm_name"],
                        strategy=r["strategy"],
                        mode=mode,
                        policy=p["policy"],
                        service=service,
                        invoices=len(p["rows"]),
                        **metrics,
                        ap_v8=3 * old[k]["kpi_indices"]["ap_match"],
                        ap_v9=3 * r["kpi_indices"]["ap_match"],
                        points_v8=100 * old[k]["firm_score"],
                        points_v9=100 * r["firm_score"],
                        rank_v8=old[k]["rank"],
                        rank_v9=r["rank"],
                        detection_weight=weight,
                        points_per_detection=ratio(
                            3 * weight, full * metrics["exceptions"]
                        ),
                        ap_fixed=3 * fixed,
                        points_fixed=100 * r["firm_score"]
                        + 3 * (fixed - metrics["score"]),
                    )
                )
            for pos, row in enumerate(
                sorted(
                    batch,
                    key=lambda item: (
                        -item["points_fixed"],
                        -new[item["team"]]["share"],
                    ),
                ),
                1,
            ):
                row["rank_fixed"] = pos
            rows.extend(batch)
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
            check(r["score"], 0, "Unexpected credit during feed outage")
    for mode in (*POLICIES, "mixed"):
        active = [
            r
            for r in rows
            if r["service"] == "live"
            and (r["mode"] in ROTATIONS if mode == "mixed" else r["mode"] == mode)
        ]
        for size in (*SIZES, None):
            group = [r for r in active if size is None or r["firms"] == size]
            print(
                mode,
                size or "all",
                len(group),
                "cases",
                sum(r["rank_v8"] != r["rank_v9"] for r in group),
                "changed ranks",
                sum(r["rank_v9"] == 1 and r["rank_v8"] != 1 for r in group),
                "changed leaders",
            )
            for key in ("ap_v8", "ap_v9"):
                delta = [r[key] - other(r, r["mode"], "ai_down")[key] for r in group]
                print(
                    key,
                    "mean",
                    round(mean(r[key] for r in group), 4),
                    "live vs outage gains",
                    sum(d > 1e-10 for d in delta),
                    "losses",
                    sum(d < -1e-10 for d in delta),
                    "mean gain",
                    round(mean(delta), 4),
                )
    strict = [r for r in rows if r["mode"] == "strict" and r["service"] == "live"]
    risk = [(r, other(r, "delegated", "live")) for r in strict]
    small = [r for r in strict if 0 < r["exceptions"] < 5]
    print("Strict trials with reduced weight", len(small), "of", len(strict))
    print(
        "Taper changed",
        sum(r["rank_v9"] != r["rank_fixed"] for r in strict),
        "strict ranks",
    )
    print(
        "Count, fixed vs tapered firm points per missed detection with clean invoices"
    )
    for k in (1, 2, 3, 4, 5, 10):
        w = min(40, 8 * k)
        print(k, round(1.2 / k, 4), round(3 * w / ((60 + w) * k), 4))
    more = [(s, d) for s, d in risk if d["incorrect"] > s["incorrect"]]
    print(
        "Additional wrong approvals",
        sum(d["incorrect"] - s["incorrect"] for s, d in risk),
        "in",
        len(more),
        "cases",
    )
    for key in ("ap_v8", "ap_v9"):
        print(key, "penalized", sum(d[key] < s[key] for s, d in more), "of", len(more))


def edge_checks():
    """One-document and empty-quarter checks, separate from the paired simulations."""
    from app.transformation.invoice_controls import measure

    clean = dict(
        received=1000,
        billed=1000,
        accepted=100,
        amount=100,
        actor="ERP",
        online=True,
        cleared=True,
        observed=100,
        reason="Documents agree",
        manual=15,
        minutes=1,
    )
    bad = dict(
        clean, amount=102, actor="AI", manual=47, minutes=46, reason="Within policy"
    )
    cases = [
        ([], 0, 0.37),
        ([clean], 60, 1),
        ([dict(bad, cleared=False, reason="Discrepancy", minutes=33)], 28, 1),
        ([bad], 28, 5 / 98),
        ([dict(bad, cleared=False, reason="Receipt unavailable", minutes=47)], 28, 0),
    ]
    for rows, denominator, expected in cases:
        rate = ratio(
            sum(x["cleared"] and x["accepted"] == x["amount"] for x in rows), len(rows)
        )
        report = dict(rows=rows, delivery=dict(retry_minutes=0), rate=rate)
        observed, _, weight = measure(report, 0.37)
        check(weight, denominator, "Missing-component weight")
        check(observed["score"], expected, "Single-invoice or carry-forward score")
        if rows:
            check(controls(report)["score"], expected, "Independent edge calculation")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    edge_checks()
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
