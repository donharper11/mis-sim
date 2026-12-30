"""Compare frozen v7 and measured v8 on the same course plans. No external I/O."""

import argparse
import json
from collections import defaultdict
from statistics import mean
from pathlib import Path

from scripts.review_measures import (
    PLANS,
    trial,
    save,
    require,
    operations,
    PACK,
    load_runtime_pack,
    student_catalogue,
)
from app.transformation import measured, score_evidence
from scripts.e6_calibration import (
    ACTIONS,
    receipt_delivery,
    run_round,
    new_section,
    OPENING_COMPANY_NAMES,
    STRATEGIES,
)


def preview(pack):
    """Find an invoice reversal on the six-company path for the student exercise."""
    s = new_section(
        pack,
        [
            dict(key=str(i + 1), name=name, strategy=STRATEGIES[i % 4])
            for i, name in enumerate(OPENING_COMPANY_NAMES)
        ],
    )
    for t in range(1, 11):
        actions = (
            ACTIONS.get(t, [])
            if t != 4
            else [*ACTIONS[4][:-1], dict(ap_policy="delegated")]
        )
        services = dict.fromkeys(receipt_delivery.BASE_RISK, False)
        services["integration"] = None
        run_round(
            s,
            {f.key: actions for f in s.teams},
            {f.key: dict(receipt_conditions=services) for f in s.teams},
        )
        for team in s.teams:
            if any(
                x["actor"] == "AI" and x["cleared"] and not x["first"]
                for x in team.records[-1]["payables"]["rows"]
            ):
                return score_evidence.audit(s, team, list(enumerate(team.records, 1)))
    raise ValueError("Expected at least one reversal in the classroom example")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    root = cli.parse_args().directory
    root.mkdir(exist_ok=True, parents=True)
    source = student_catalogue(load_runtime_pack(PACK))
    data = preview(
        operations.configure(source, operations.MEASURED_PROFILE)["competition"]
    )
    (root / "measured.json").write_text(json.dumps(data), encoding="utf-8")
    results = []
    scores = []
    examples = []
    for version in operations.PEOPLE_PROFILES:
        pack = operations.configure(source, version)["competition"]
        for n in (1, 3, 6, 10):
            panel = defaultdict(list)
            for rotation in range(len(PLANS)):
                for row in trial(pack, n, rotation):
                    key = row["metric"]
                    if key in measured.LABELS:
                        panel[key].append(row)
                    if key == "trained":
                        if version == operations.MEASURED_PROFILE:
                            require(
                                abs(row["value"] - row["shadow_coverage"]) < 1e-10,
                                "Incorrect training scope",
                            )
                        scores.append(
                            dict(
                                profile=version,
                                size=n,
                                rotation=rotation,
                                quarter=row["period"],
                                firm=row["firm"],
                                plan=row["plan"],
                                score=row["firm_score"],
                                rank=row["rank"],
                            )
                        )
            for key, rows in panel.items():
                require(len(rows) == n * 60, "Missing firm close")
                values = [r["value"] for r in rows]
                indices = [r["index"] for r in rows]
                results.append(
                    dict(
                        profile=version,
                        size=n,
                        metric=key,
                        count=len(values),
                        lowest=round(min(values), 6),
                        mean=round(mean(values), 6),
                        highest=round(max(values), 6),
                        zero_credit=indices.count(0),
                        full_credit=indices.count(1),
                    )
                )
                examples.extend(
                    dict(r, profile=version)
                    for r in rows
                    if n == 6 and r["rotation"] == 0 and r["plan"] == "managed ERP"
                )
    save(root, "v8-ranges.csv", results)
    save(root, "v8-scores.csv", scores)
    save(
        root,
        "v8-example.csv",
        [
            {k: r[k] for k in ("profile", "period", "metric", "value", "points")}
            for r in examples
        ],
    )
    print(f"Audited {len(scores)} firm closes")


if __name__ == "__main__":
    main()
