"""Read-only v7 score sensitivity review. Run with PYTHONPATH=. from backend."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

from scripts.e6_calibration import (
    PACK,
    ACTIONS,
    STRATEGIES,
    OPENING_COMPANY_NAMES,
    load_runtime_pack,
    student_catalogue,
    operations,
    new_section,
    run_round,
    score_evidence,
    require,
)


def coverage(pack, firm, t):
    """Conservative estimate. Assume overlapping trainees, cap by licences and exclude pending systems."""
    reach = dict.fromkeys(pack["unit_groups"], 0.0)
    for k, share in firm.train_existing_targets.items():
        for u in pack["baseline_targets"].get(k, []):
            reach[u] = max(reach[u], share)
    for opt in firm.live_options(t):
        for u, w in opt.unit_scope.items():
            if w > 0:
                rollout = 0 if opt.rollout == "none" else opt.train * opt.licences
                later = min(opt.licences, firm.train_existing_targets.get(opt.key, 0))
                reach[u] = max(reach[u], rollout, later)
    users = {k: u["users"] for k, u in pack["unit_groups"].items()}
    return sum(users[k] * v for k, v in reach.items()) / sum(users.values())


def profile(pack, n):
    return new_section(
        pack,
        [
            dict(
                key=str(i + 1),
                name=OPENING_COMPANY_NAMES[i] if i < 6 else f"Firm {i+1}",
                strategy=STRATEGIES[i % 4],
            )
            for i in range(n)
        ],
    )


PLANS = {
    "legacy": {},
    "IT training": {
        1: [dict(buy="cloud", train=0.2)],
        2: [dict(existing_training="cloud")],
    },
    "managed ERP": ACTIONS,
    "guides": {
        1: [
            dict(buy="knowledge", licences=0.25, train=0.8),
            dict(buy="collab", licences=0.25, train=0.8),
        ]
    },
    "host": {1: [dict(buy="cloud", addons={"security": 100}, rollout_sponsor=70)]},
    "data": {1: [dict(cleanse="vendor"), dict(govern="item")]},
}


def trial(pack, n, rotation):
    s = profile(pack, n)
    policies = {
        f.key: list(PLANS)[(i + rotation) % len(PLANS)] for i, f in enumerate(s.teams)
    }
    for t in range(1, 11):
        run_round(s, {k: PLANS[p].get(t, []) for k, p in policies.items()})
        adjusted = {}
        rows = []
        for f in s.teams:
            r = f.records[-1]
            audit = score_evidence.audit(s, f, list(enumerate(f.records, 1)))
            shadow = coverage(pack, f, t)
            adjusted[f.key] = r["firm_score"] + 0.05 * (shadow - r["kpis"]["trained"])
            for item in audit["rows"]:
                rows.append(
                    dict(
                        size=n,
                        rotation=rotation,
                        period=t,
                        firm=f.key,
                        plan=policies[f.key],
                        metric=item["key"],
                        raw=item["raw"],
                        value=item["value"],
                        index=item["index"],
                        points=item["points"],
                        shadow_coverage=shadow if item["key"] == "trained" else "",
                    )
                )
        order = sorted(
            s.teams, key=lambda f: (-adjusted[f.key], -f.records[-1]["share"])
        )
        ranks = {f.key: i + 1 for i, f in enumerate(order)}
        for row in rows:
            key = row["firm"]
            if row["metric"] == "trained":
                r = s.teams[int(key) - 1].records[-1]
                row.update(
                    rank=r["rank"],
                    shadow_rank=ranks[key],
                    firm_score=r["firm_score"],
                    shadow_score=adjusted[key],
                )
            yield row


def controls(pack):
    out = []
    for label, ds in [
        ("no training", []),
        ("owned host", [dict(buy="cloud", train=0.2)]),
        ("retrain host", [dict(buy="cloud", train=0.2)]),
        ("parallel hosts", [dict(buy="cloud"), dict(buy="onprem"), dict(buy="collab")]),
        ("server room", [dict(existing_training="server_room")]),
        ("email", [dict(existing_training="email")]),
        ("pending ERP", [dict(buy="kingdee")]),
        ("quarter licences", [dict(buy="knowledge", licences=0.25, train=1)]),
        ("no rollout", [dict(buy="knowledge", rollout="none", train=1)]),
    ]:
        s = profile(pack, 1)
        for t in (1, 2, 3):
            later = (
                [dict(existing_training="cloud")]
                if label == "retrain host" and t == 2
                else []
            )
            run_round(s, {"1": ds if t == 1 else later})
            f = s.teams[0]
            r = f.records[-1]
            score_evidence.audit(s, f, list(enumerate(f.records, 1)))
            out.append(
                dict(
                    case=label,
                    period=t,
                    trained=r["kpis"]["trained"],
                    coverage=coverage(pack, f, t),
                    score=r["firm_score"],
                    change_health=r["kpis"]["change_health"],
                    trust=r["kpis"]["trust"],
                    training_cost_usd=round(
                        1e6
                        * (
                            r["traces"]["training_existing_cost"]
                            + sum(
                                e["lines"][0][1]
                                for e in r["ledger_entries"]
                                if e["category"] == "training"
                            )
                        ),
                        2,
                    ),
                )
            )
    return out


def save(root, name, rows):
    with (root / name).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def grades(panel):
    """Compare classroom positions using the two course grading modes."""
    groups = defaultdict(list)
    for r in panel:
        if r["size"] > 1:
            groups[(r["size"], r["rotation"], r["firm"])].append(r)
    for mode in ("final", "average"):
        markets = defaultdict(list)
        for (size, rotation, firm), series in groups.items():
            require(
                [r["period"] for r in series] == list(range(1, 11)),
                "missing grade history",
            )
            used = series[-1:] if mode == "final" else series
            values = [
                round(sum(r[k] for r in used) / len(used), 6)
                for k in ("firm_score", "shadow_score")
            ]
            markets[(size, rotation)].append((firm, *values))
        for (size, rotation), scores in markets.items():
            for firm, base, shadow in scores:
                yield dict(
                    mode=mode,
                    size=size,
                    rotation=rotation,
                    firm=firm,
                    grade=base,
                    shadow=shadow,
                    position=1 + sum(b > base for _, b, _ in scores),
                    shadow_position=1 + sum(s > shadow for _, _, s in scores),
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(exist_ok=True, parents=True)
    pack = operations.configure(
        student_catalogue(load_runtime_pack(PACK)), operations.PEOPLE_PROFILE
    )["competition"]
    save(args.directory, "training-controls.csv", controls(pack))
    panel = defaultdict(list)
    for n in [1, 3, 6, 10]:
        for rotation in range(len(PLANS)):
            for row in trial(pack, n, rotation):
                panel[row["metric"]].append(row)
    summary = []
    for k, rows in panel.items():
        require(len(rows) == 1200, "incomplete panel")
        vals = [r["index"] for r in rows]
        summary.append(
            dict(
                metric=k,
                observations=len(vals),
                zero=sum(x == 0 for x in vals),
                full=sum(x == 1 for x in vals),
                minimum=round(min(vals), 5),
                average=round(mean(vals), 5),
                maximum=round(max(vals), 5),
                min_points=round(min(r["points"] for r in rows), 5),
                max_points=round(max(r["points"] for r in rows), 5),
            )
        )
    save(args.directory, "score-ranges.csv", summary)
    save(args.directory, "training-panel.csv", panel["trained"])
    save(args.directory, "grade-review.csv", list(grades(panel["trained"])))


if __name__ == "__main__":
    main()
