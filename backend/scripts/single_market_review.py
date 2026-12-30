"""Offline solo market review. From backend, PYTHONPATH=. python3 scripts/single_market_review.py"""

import argparse
import csv
import json
from copy import deepcopy
from pathlib import Path
from statistics import mean

from app.simulation.content import load_runtime_pack
from app.transformation import operations, receipt_delivery, score_evidence
from app.transformation.catalogue import student_catalogue
from app.transformation.competition import (
    OPENING_COMPANY_NAMES,
    new_section,
    run_round,
    section_from_state,
    section_to_state,
)
from app.transformation.single_market import calibrate
from scripts.e6_calibration import ACTIONS, PACK, require


def close(section, t, route):
    conditions = dict.fromkeys(receipt_delivery.BASE_RISK, False)
    conditions["integration"] = None
    choices = [*deepcopy(ACTIONS.get(t, [])), {"ap_route": route}]
    return run_round(
        section, {"1": choices}, {"1": {"receipt_conditions": conditions}}
    )["1"]


def trial(pack, name, route):
    section = new_section(
        pack, [{"key": "1", "name": name, "strategy": "cost_leadership"}]
    )
    for t in range(1, 11):
        if t == 6:
            raw = json.loads(json.dumps(section_to_state(section)))
            records = json.loads(json.dumps({"1": section.teams[0].records}))
            resumed = section_from_state(pack, raw, records)
            require(resumed.pack == section.pack, "Restored market size changed")
        record = close(section, t, route)
        team = section.teams[0]
        if t >= 6:
            require(close(resumed, t, route) == record, "Restored company diverged")
        evidence = score_evidence.audit(section, team, list(enumerate(team.records, 1)))
        require(len(evidence["rows"]) == 21, "Incomplete score evidence")
        sales = record["payables"]["sales"]
        require(
            sales["connected"] == (t >= 4 and route == "auto"),
            "Unexpected picking route",
        )
        yield dict(
            profile=pack[operations.SETTING],
            company=name,
            route=route,
            quarter=t,
            market=sum(section.prev_potential.values()),
            opening_share=team.start_share,
            connected=sales["connected"],
            new_units=sales["ordered_milli"] / 1000,
            carried_in=sales["opening_milli"] / 1000,
            shipped=sales["shipped_milli"] / 1000,
            cancelled=sales["cancelled_milli"] / 1000,
            carried_out=sales["open_milli"] / 1000,
            on_time=record["kpis"]["on_time"],
            fill=record["kpis"]["fill"],
            score=record["firm_score"],
        )


def review(pack, scenario):
    original = deepcopy(pack)
    rows = []
    for name in (*OPENING_COMPANY_NAMES, "Generic firm"):
        for route in ("manual", "auto"):
            rows.extend(trial(pack, name, route))
    for row in rows:
        row["scenario"] = scenario
    require(pack == original, "Solo run mutated shared competition pack")
    for route in ("manual", "auto"):
        active = [r for r in rows if r["quarter"] >= 4 and r["route"] == route]
        print(scenario, route, len(active), "firm-quarters after cutover")
        for field in ("new_units", "on_time", "fill", "cancelled", "score"):
            values = [r[field] for r in active]
            print(
                field, "min/mean/max", *(round(f(values), 5) for f in (min, mean, max))
            )
        print("Zero on-time closes", sum(r["on_time"] == 0 for r in active))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    content = student_catalogue(load_runtime_pack(PACK))
    measured = operations.configure(content, operations.MEASURED_PROFILE)["competition"]
    controls = operations.configure(content, operations.CONTROL_PROFILE)["competition"]
    # Keep the scoring rule fixed for the second run to isolate the market change.
    rows = review(measured, "v8")
    resized = review(calibrate(measured, 1), "v8 market adjustment only")
    pilot = review(controls, "v9")
    # V9 also changes supplier terms, sales pricing and training. Only the market inputs are shared.
    for base, actual in zip(resized, pilot, strict=True):
        require(
            base["market"] == actual["market"]
            and base["opening_share"] == actual["opening_share"],
            "Market inputs changed",
        )
    rows.extend(resized)
    rows.extend(pilot)
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(
                output, fieldnames=list(rows[0]), lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
