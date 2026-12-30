"""Compare AP floors offline using fixed opening states in four Quellis v7 markets."""

import argparse
import csv
from copy import deepcopy
from pathlib import Path
from statistics import median

from app.simulation.content import load_runtime_pack
from app.transformation import operations, payables, receipt_delivery, score_evidence
from app.transformation.catalogue import student_catalogue
from app.transformation.competition import OPENING_COMPANY_NAMES, new_section, run_round
from scripts import e6_calibration as e6

SIZES = (1, 3, 6, 10)
FLOORS = (60, 50, 40)
POLICIES = ("review", "strict", "delegated")
ROTATIONS = ("mixed_1", "mixed_2", "mixed_3")


def branch(opening, mode, service):
    section = deepcopy(opening)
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
    records = run_round(
        section, actions, {k: dict(receipt_conditions=conditions) for k in actions}
    )
    for team in section.teams:
        score_evidence.audit(section, team, list(enumerate(team.records, 1)))
    return section, records


def document_counts(p):
    """Separate correct matches, correct invoices referred for review, and reversals."""
    good = misses = errors = reversed_count = routed = 0
    for x in p["rows"]:
        clean = x["billed"] == x["received"] and x["amount"] == x["accepted"]
        automatic = x["cleared"]
        e6.require(x["first"] == (automatic and clean), "Incorrect first-pass credit")
        if x["actor"] == "AI":
            routed += 1
            cutoff = payables.POLICIES[p["policy"]]
            e6.require(
                automatic == (cutoff is not None and x["confidence"] >= cutoff),
                "Policy mismatch",
            )
        good += int(automatic and clean)
        misses += int(not automatic and clean)
        errors += int(not clean)
        reversed_count += int(automatic and not clean)
    e6.require(
        good == p["matched"] and good + misses + errors == len(p["rows"]),
        "Document count mismatch",
    )
    return dict(
        invoices=len(p["rows"]),
        ai=routed,
        matched=good,
        clean_referred=misses,
        discrepancies=errors,
        wrong_clearances=reversed_count,
    )


def measure(records, mode, service):
    rows = []
    for key, r in records.items():
        p = r["payables"]
        metrics = e6.observations(r)
        row = dict(
            firms=len(records),
            period=r["round"],
            team=key,
            company=r["firm_name"],
            strategy=r["strategy"],
            mode=mode,
            policy=p["policy"],
            service=service,
            **document_counts(p),
            rate=metrics["rate"],
            minutes=metrics["required_minutes"],
            overtime_cents=metrics["overtime_cents"],
            backlog=metrics["backlog"],
        )
        for floor in FLOORS:
            points = 3 * e6.index(row["rate"], floor / 100, 0.97)
            row[f"ap_{floor}"] = points
            delta = points - row["ap_60"]
            row[f"score_{floor}"] = 100 * r["firm_score"] + delta
        rows.append(row)
    for floor in FLOORS:
        # Preserve the engine's share tie-break and roster order on exact ties.
        ranking = sorted(
            rows, key=lambda x: (-x[f"score_{floor}"], -records[x["team"]]["share"])
        )
        for rank, row in enumerate(ranking, 1):
            row[f"rank_{floor}"] = rank
            if floor == 60:
                e6.require(
                    records[row["team"]]["rank"] == rank, "Baseline ranking mismatch"
                )
    return rows


def experiment(pack, n):
    section = new_section(
        pack,
        [
            dict(
                key=str(i + 1),
                name=OPENING_COMPANY_NAMES[i]
                if i < len(OPENING_COMPANY_NAMES)
                else f"Firm {i+1}",
                strategy=e6.STRATEGIES[i % 4],
            )
            for i in range(n)
        ],
    )
    for t in range(1, 5):
        e6.close(section, t, False)
    for t in range(5, 11):
        following, reference = branch(section, "strict", "live")
        _, down = branch(section, "strict", "ai_down")
        for mode in POLICIES + ROTATIONS:
            live = reference if mode == "strict" else branch(section, mode, "live")[1]
            outage = down if mode == "strict" else branch(section, mode, "ai_down")[1]
            for k, record in live.items():
                e6.pair(record, outage[k], n)
                for x, y in zip(
                    record["payables"]["rows"],
                    reference[k]["payables"]["rows"],
                    strict=True,
                ):
                    for field in (
                        "ref",
                        "ordered",
                        "received",
                        "accepted",
                        "billed",
                        "amount",
                        "actor",
                        "confidence",
                    ):
                        e6.require(
                            x[field] == y[field],
                            "Invoice inputs changed across policies",
                        )
                e6.require(
                    record["demand_by_segment"] == reference[k]["demand_by_segment"],
                    "Demand changed",
                )
                e6.require(
                    record["payables"]["sales"] == reference[k]["payables"]["sales"],
                    "Sales changed",
                )
                e6.require(
                    outage[k]["payables"]["rows"] == down[k]["payables"]["rows"],
                    "Policy affected AI outage",
                )
                e6.check(
                    outage[k]["firm_score"],
                    down[k]["firm_score"],
                    "Policy affected outage score",
                )
            yield from measure(live, mode, "live")
            yield from measure(outage, mode, "ai_down")
        _, feed = branch(section, "strict", "feed_down")
        for k, r in feed.items():
            e6.require(
                r["demand_by_segment"] == reference[k]["demand_by_segment"],
                "Demand changed",
            )
            e6.require(
                all(x["interruption"] == "failed" for x in r["payables"]["rows"]),
                "Feed still operating",
            )
        yield from measure(feed, "strict", "feed_down")
        section = following


def report(rows):
    lookup = {
        (r["firms"], r["period"], r["team"], r["mode"], r["service"]): r for r in rows
    }
    e6.require(len(lookup) == len(rows) == sum(SIZES) * 6 * 13, "Unexpected AP sample")
    for r in rows:
        if r["mode"] in ROTATIONS:
            uniform = lookup[
                r["firms"], r["period"], r["team"], r["policy"], r["service"]
            ]
            e6.check(
                r["score_60"],
                uniform["score_60"],
                "Peer policies altered individual results",
            )
    for mode in POLICIES + ("mixed",):
        for size in (*SIZES, None):
            live = [
                r
                for r in rows
                if (r["mode"] in ROTATIONS if mode == "mixed" else r["mode"] == mode)
                and r["service"] == "live"
                and size in (None, r["firms"])
            ]
            pairs = [
                (r, lookup[r["firms"], r["period"], r["team"], r["mode"], "ai_down"])
                for r in live
            ]
            print(
                mode,
                size or "all",
                len(live),
                "pairs",
                sum(a["rate"] > b["rate"] for a, b in pairs),
                "raw gains",
                sum(r["wrong_clearances"] for r in live),
                "wrong clearances",
                "median invoices",
                median(r["invoices"] for r in live),
            )
            for f in FLOORS:
                gains = [a[f"ap_{f}"] - b[f"ap_{f}"] for a, b in pairs]
                moved = [r for r in live if r[f"rank_{f}"] != r["rank_60"]]
                print(
                    f,
                    "points gained",
                    sum(g > 0 for g in gains),
                    "mean",
                    round(sum(gains) / len(gains), 4),
                    "zero",
                    sum(r[f"ap_{f}"] == 0 for r in live),
                    "changed ranks",
                    len(moved),
                    "new leaders",
                    sum(r[f"rank_{f}"] == 1 for r in moved),
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    pack = operations.configure(
        student_catalogue(load_runtime_pack(e6.PACK)), operations.PEOPLE_PROFILE
    )["competition"]
    rows = [r for n in SIZES for r in experiment(pack, n)]
    report(rows)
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
