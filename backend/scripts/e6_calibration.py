"""Offline Quellis 0.9 v7 controlled AI invoice service interruptions.

Run from backend with PYTHONPATH=. python3 scripts/e6_calibration.py.
"""

import argparse
import csv
import json
from copy import deepcopy
from math import isclose
from pathlib import Path
from statistics import mean, median

from app.simulation.content import load_runtime_pack
from app.transformation import operations, receipt_delivery, score_evidence
from app.transformation.catalogue import student_catalogue
from app.transformation.competition import OPENING_COMPANY_NAMES, new_section, run_round
from app.transformation.invoice_register import SCALE
from app.transformation.payables import OVERTIME_CENTS

PACK = Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
STRATEGIES = (
    "cost_leadership",
    "differentiation",
    "customer_supplier_intimacy",
    "focus_strategy",
)
ACTIONS = {
    1: [dict(buy="kingdee", addons={"automation": 100})],
    3: [
        dict(ap_parallel="kingdee"),
        dict(buy="integration", addons={"integration": 100}),
    ],
    4: [dict(ap_transfer="kingdee"), dict(buy="ai_invoice"), dict(ap_policy="strict")],
}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def check(actual, expected, label):
    require(isclose(actual, expected, abs_tol=1e-10, rel_tol=1e-10), label)


def index(raw, low, high):
    return max(0.0, min(1.0, (raw - low) / (high - low)))


def observations(record):
    """Reconstruct the two affected measures from source records."""
    p = record["payables"]
    rows, w = p["rows"], p["workforce"]
    require(rows and p["version"] == 7, "Expected v7 with new invoices")
    matched = sum(
        x["cleared"] and x["received"] == x["billed"] and x["accepted"] == x["amount"]
        for x in rows
    )
    require(matched == p["matched"], "Incorrect first-pass numerator")
    raw = matched / len(rows)
    check(record["kpis"]["ap_match"], raw, "Incorrect AP match rate")
    check(
        record["kpi_indices"]["ap_match"], index(raw, 0.60, 0.97), "Incorrect AP index"
    )
    require(
        not record["kpi_contributions"]["ap_match"]
        and not any(
            "ap_match" in item["kpi_contributions"]
            for item in record["value_ledger"].values()
        ),
        "Duplicate AP capability benefit",
    )
    overtime = max(0, w["used"] - w["regular"]) * OVERTIME_CENTS
    posts = [e for e in record["ledger_entries"] if e["category"] == "ap_overtime"]
    require(
        len(posts) == int(bool(overtime)) and overtime == p["overtime"],
        "Overtime allocation",
    )
    check(-sum(e["cash_effect"] for e in posts), overtime / SCALE, "Overtime cash")
    income = record["income_statement"]
    margin = income["operating_profit"] / income["revenue"]
    check(record["kpis"]["op_margin"], margin, "Operating margin")
    check(record["kpi_indices"]["op_margin"], index(margin, 0, 0.15), "Margin index")
    return dict(
        matched=matched,
        rate=raw,
        ap_index=index(raw, 0.60, 0.97),
        required_minutes=sum(x["minutes"] for x in rows),
        worked_minutes=w["processing_minutes"],
        backlog=w["backlog_count"],
        overtime_cents=overtime,
        margin=margin,
        margin_index=index(margin, 0, 0.15),
        **record["perspectives"],
        score=record["firm_score"],
    )


def pair(live, down, size):
    """Given identical opening balances and demand, only AP and margin may change."""
    for key in (
        "firm",
        "round",
        "demand_by_segment",
        "price",
        "suppliers",
        "live_option_costs",
        "capabilities",
    ):
        require(live[key] == down[key], f"Uncontrolled change in {key}")
    p, q = live["payables"], down["payables"]
    require(
        p["sales"] == q["sales"] and p["stock"] == q["stock"], "Sales or stock changed"
    )
    routed = 0
    for x, y in zip(p["rows"], q["rows"], strict=True):
        for key in ("ref", "ordered", "received", "accepted", "billed", "amount"):
            require(x[key] == y[key], "Different supplier documents")
        if x["actor"] == "AI":
            routed += 1
            require(
                y["actor"] == "Finance" and y["interruption"] == "ai_invoice",
                "Missing fallback",
            )
        else:
            require(
                x["actor"] == y["actor"] and x["first"] == y["first"],
                "Unrelated routing changed",
            )
    require(bool(routed) == (live["round"] >= 5), "AI rollout timing changed")
    a, b = observations(live), observations(down)
    if routed:
        require(
            a["required_minutes"] < b["required_minutes"],
            "AI removal did not increase verification work",
        )
    else:
        require(a == b, "Service interruption affected a pre-launch quarter")
    cost_change = (b["overtime_cents"] - a["overtime_cents"]) / SCALE
    check(
        live["income_statement"]["operating_profit"]
        - down["income_statement"]["operating_profit"],
        cost_change,
        "Additional operating benefit beyond posted overtime",
    )
    for key, value in live["kpis"].items():
        if key not in ("ap_match", "op_margin"):
            check(value, down["kpis"][key], f"Unexpected delta in {key}")
    internal = 0.12 * (a["ap_index"] - b["ap_index"])
    financial = 0.35 * (a["margin_index"] - b["margin_index"])
    for key, delta in (
        ("customer", 0),
        ("learning", 0),
        ("internal", internal),
        ("financial", financial),
    ):
        check(a[key] - b[key], delta, f"Duplicate or missing {key} benefit")
    check(
        a["score"] - b["score"],
        0.25 * (internal + financial),
        "Duplicate or missing firm score benefit",
    )
    return dict(
        firms=size,
        team=live["firm_name"],
        strategy=live["strategy"],
        period=live["round"],
        invoices=len(p["rows"]),
        routed=routed,
        **{
            f"{k}_{mode}": v
            for mode, obs in (("live", a), ("down", b))
            for k, v in obs.items()
        },
        score_points=100 * (a["score"] - b["score"]),
    )


def negative_tests(section, team, live, down, size):
    """Inject defects into disposable copies of a pair with a positive observed effect."""
    for defect in ("proxy", "score"):
        bad = deepcopy(live)
        if defect == "proxy":
            bad["kpi_contributions"]["ap_match"]["ai_invoice_matching"] = 0.01
            expected = "Duplicate AP capability benefit"
            audit_error = "Stale or duplicate AP benefit"
        else:
            # A second copy of the same benefit keeps the total consistent with
            # the inflated perspective. The independent paired test must object.
            extra = live["perspectives"]["internal"] - down["perspectives"]["internal"]
            bad["perspectives"]["internal"] += extra
            bad["firm_score"] += 0.25 * extra
            expected = "Duplicate or missing internal benefit"
            audit_error = "Score evidence mismatch for internal"
        try:
            pair(bad, down, size)
        except ValueError as exc:
            require(str(exc) == expected, f"Unexpected failure in negative test: {exc}")
        else:
            raise ValueError(f"Accepted duplicate {defect} benefit")
        history = list(enumerate(team.records, 1))
        history[-1] = (section.round_no, bad)
        try:
            score_evidence.audit(section, team, history)
        except ValueError as exc:
            require(str(exc) == audit_error, f"Unexpected score audit error: {exc}")
        else:
            raise ValueError(f"Score audit accepted duplicate {defect} benefit")


def close(section, t, disabled):
    conditions = dict.fromkeys(receipt_delivery.BASE_RISK, False)
    conditions.update(integration=None, ai_invoice=disabled)
    return run_round(
        section,
        {team.key: ACTIONS.get(t, []) for team in section.teams},
        {team.key: dict(receipt_conditions=conditions) for team in section.teams},
    )


def experiment(pack, size, preview=None):
    section = new_section(
        pack,
        [
            dict(key=str(i + 1), name=name, strategy=STRATEGIES[i % len(STRATEGIES)])
            for i, name in enumerate(OPENING_COMPANY_NAMES[:size])
        ],
    )
    rows = []
    negative = False
    for t in range(1, 11):
        # Only the healthy close carries forward. The outage lasts one quarter.
        branch = deepcopy(section)
        down = close(branch, t, True)
        live = close(section, t, False)
        for state in (section, branch):
            for team in state.teams:
                evidence = score_evidence.audit(
                    state, team, list(enumerate(team.records, 1))
                )
                if (
                    preview is not None
                    and t == 5
                    and (team.name in ("Ampfield Energy", "Northstar Cell Works"))
                ):
                    key = f"{team.name} · {size} student firm" + (
                        "s" if size > 1 else ""
                    )
                    preview.setdefault(key, {})[
                        "live" if state is section else "down"
                    ] = evidence
                require(len(evidence["rows"]) == 21, "Missing score evidence")
        for key, record in live.items():
            row = pair(record, down[key], size)
            rows.append(row)
            if not negative and row["score_points"] > 1e-8:
                subject = next(team for team in section.teams if team.key == key)
                negative_tests(section, subject, record, down[key], size)
                negative = True
    require(negative, "No positive score pair to challenge")
    return rows


def summary(rows):
    active = [x for x in rows if x["routed"]]
    print(
        f'Market size {rows[0]["firms"]}, {len(rows)} pairs, {len(active)} with AI routing'
    )
    print(
        "Routed",
        sum(r["routed"] for r in active),
        "of",
        sum(r["invoices"] for r in active),
    )
    for mode in ("live", "down"):
        rates = [r["rate_" + mode] for r in active]
        print(
            mode,
            "min/median/max",
            *(f"{f:.2%}" for f in (min(rates), median(rates), max(rates))),
            "floor",
            sum(f <= 0.60 for f in rates),
            "ceiling",
            sum(f >= 0.97 for f in rates),
        )
    print(
        "Raw gains",
        sum(r["rate_live"] > r["rate_down"] for r in active),
        "Overtime reductions",
        sum(r["overtime_cents_live"] < r["overtime_cents_down"] for r in active),
    )
    for floor in (0.60, 0.50, 0.40):
        gains = [
            3
            * (index(r["rate_live"], floor, 0.97) - index(r["rate_down"], floor, 0.97))
            for r in active
        ]
        print(
            f"K15 floor {floor:.0%}: {sum(g>0 for g in gains)} increases, mean {mean(gains):.4f} points"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Write one row per paired close")
    parser.add_argument(
        "--preview",
        type=Path,
        help="Write paired round 5 evidence for the browser check",
    )
    preview = {}
    args = parser.parse_args()
    pack = operations.configure(
        student_catalogue(load_runtime_pack(PACK)), operations.PEOPLE_PROFILE
    )["competition"]
    pairs = []
    for size in (6, 1):
        rows = experiment(pack, size, preview)
        for row in rows:
            if row["period"] == 5:
                key = f"{row['team']} · {size} student firm" + ("s" if size > 1 else "")
                if key in preview:
                    preview[key]["comparison"] = row
        summary(rows)
        pairs.extend(rows)
    if args.preview:
        args.preview.write_text(json.dumps(preview), encoding="utf-8")
    if args.csv:
        with args.csv.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(pairs[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(pairs)
    print("Paired controls passed. Duplicate proxy and score credits rejected.")


if __name__ == "__main__":
    main()
