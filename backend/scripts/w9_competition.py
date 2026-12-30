"""Four or six rival firms. Run from backend with PYTHONPATH=. python3 scripts/w9_competition.py."""

import csv
from functools import partial
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

from app.simulation.content import load_runtime_pack
from app.transformation import handover, operations, score_evidence, implementation
from app.transformation.competition import (
    run_round,
    section_from_state,
    section_to_state,
)
from scripts.e6_calibration import PACK, require
from scripts.w8_calibration import STRATEGIES

PATHS = (
    ("orders", "salesforce"),
    ("orders", "hubspot"),
    ("orders", "kingdee"),
    ("inventory", "scm_suite"),
    ("employees", "workday"),
    ("receivables", "kingdee"),
)


def choices(t, key, target):
    if t == 1:
        return [dict(buy="kingdee", addons={"automation": 100})]
    if t == 2 and target != "kingdee":
        return [dict(buy=target)]
    if t == 3:
        return [dict(buy="integration"), dict(ap_parallel="kingdee")]
    if t == 4:
        return [
            dict(ap_transfer="kingdee"),
            dict(
                implementation=dict(
                    module="service",
                    target="integration",
                    choice="activate",
                    mapping={},
                )
            ),
        ]
    if t in (5, 6):
        return [
            dict(
                implementation=dict(
                    module=key,
                    target=target,
                    choice="test" if t == 5 else "deploy",
                    mapping={f: f for f in implementation.BOOKS[key].mapped}
                    if t == 5
                    else {},
                )
            )
        ]
    return []


SCENARIOS = (
    (False, 0, False, False),
    (True, 0, False, False),
    (True, 2, False, False),
    (True, 2, True, False),
    (True, 0, False, True),
)


def play(args, version=1, firms=6):
    rotation, limited, (common_orders, shift, delay, upgraded) = args
    raw = load_runtime_pack(PACK).transformation
    c = operations.configure(
        raw,
        operations.CONTROL_PROFILE,
        enterprise=True,
        implementation=version,
        limited=limited,
    )
    specs = [
        dict(
            key=str(i + 1),
            name=f"Firm {i+1}",
            strategy=STRATEGIES[(i + shift) % 4],
            objectives=[],
        )
        for i in range(firms)
    ]
    state, h = handover.generate(c, specs)
    s = section_from_state(dict(c["competition"], legacy_year=True), state, h)
    paths = {x["key"]: PATHS[(i + rotation) % 6] for i, x in enumerate(specs)}
    for t in range(1, 11):
        cmds = {team: choices(t, *path) for team, path in paths.items()}
        if t == 3 and upgraded:
            for actions in cmds.values():
                actions[0]["addons"] = {"integration": 100}
        # Late specialist purchases move from R2 to R5. ERP is already installed.
        if delay and t in (2, 5, 6, 7, 8):
            for team, (key, target) in paths.items():
                if target != "kingdee":
                    cmds[team] = choices({5: 2, 7: 5, 8: 6}.get(t, 0), key, target)
        if common_orders and t in (5, 6):
            for team, (key, _) in paths.items():
                if key != "orders":
                    cmds[team].extend(choices(t, "orders", "kingdee"))
        if t == 6 or (delay and t == 8):
            state = json.loads(json.dumps(section_to_state(s)))
            restart = section_from_state(
                s.pack, state, records_by_team={f.key: f.records for f in s.teams}
            )
            replay = run_round(restart, cmds)
        r = run_round(s, cmds)
        if t == 6 or (delay and t == 8):
            require(replay == r, "checkpoint replay drift")
        for f in s.teams:
            rec = r[f.key]
            key, target = paths[f.key]
            require(
                rec["implementations"]["books"][key]["owner"]
                == (
                    target
                    if t >= (8 if delay and target != "kingdee" else 6)
                    else "legacy"
                ),
                "incorrect owner",
            )
            require(
                rec["payables"]["credit"]["owner"] == ("kingdee" if t >= 4 else "erp"),
                "incorrect AP owner",
            )
            score_evidence.audit(s, f, [(x["round"], x) for x in f.records])
    out = []
    for f in s.teams:
        key, target = paths[f.key]
        rounds = f.records[-10:]
        live = rounds[5:]
        out.append(
            dict(
                rotation=rotation,
                upgraded=upgraded,
                delay=delay,
                shift=shift,
                common_orders=common_orders,
                limited=limited,
                seat=f.key,
                module=key,
                product=target,
                strategy=rounds[-1]["strategy"],
                mean_score=100 * mean(x["firm_score"] for x in rounds),
                final=100 * rounds[-1]["firm_score"],
                **{p: 100 * v for p, v in rounds[-1]["perspectives"].items()},
                **{
                    "points_" + k: 100
                    * rounds[-1]["kpi_indices"][k]
                    * spec["weight"]
                    * 0.25
                    for k, spec in s.pack["kpis"].items()
                },
                live_score=100 * mean(x["firm_score"] for x in live),
                **(
                    dict(
                        departures=sum(x["administration"]["vacancies"] for x in live),
                        recruitment=sum(
                            x["administration"]["overhead"]["recruitment"] for x in live
                        )
                        / 100,
                        returns=sum(
                            x["payables"]["sales"]["returned_milli"] for x in live
                        )
                        / 1000,
                        checked=sum(
                            x["operating_value"]["verified_receipts"] for x in live
                        ),
                        overdue=mean(
                            x["payables"]["sales"]["overdue_cents"] for x in live
                        )
                        / 100,
                        delivered=mean(x["kpis"]["on_time"] for x in live),
                    )
                    if version == 2
                    else {}
                ),
                connected=sum(x["payables"]["sales"]["connected"] for x in live),
                fill=mean(x["kpis"]["fill"] for x in live),
                net_income=sum(x["income_statement"]["net_income"] for x in rounds),
            )
        )
    return out


FOUR = [(True, shift, False, False) for shift in (1, 3)]


def summarize(source, firms=6):
    """Read the full replay CSV and write a small, auditable comparison."""
    rows = list(csv.DictReader(source))
    cases = FOUR if firms == 4 else SCENARIOS
    require(len(rows) == len(cases) * 12 * firms, "Incomplete matrix")
    writer = None
    for shared, shift, late, upgraded in cases:
        batch = [
            row
            for row in rows
            if (row["common_orders"], row["shift"], row["delay"], row["upgraded"])
            == (str(shared), str(shift), str(late), str(upgraded))
        ]
        require(len(batch) == 12 * firms, "Incomplete scenario")
        for row in batch:
            total = sum(float(v) for k, v in row.items() if k.startswith("points_"))
            require(abs(total - float(row["final"])) < 1e-8, "Points do not reconcile")
        winners = {"mean_score": [], "final": []}
        for i, limited in product(range(6), (False, True)):
            group = [
                r
                for r in batch
                if (r["rotation"], r["limited"]) == (str(i), str(limited))
            ]
            require(
                len(group) == firms
                and {(r["module"], r["product"]) for r in group}
                == {PATHS[(i + j) % 6] for j in range(firms)},
                "Missing rival",
            )
            for k in winners:
                best = max(float(r[k]) for r in group)
                leaders = [r for r in group if float(r[k]) == best]
                require(len(leaders) == 1, "Joint leaders require separate reporting")
                winners[k].extend(leaders)
        for key, target in PATHS:
            rivals = [r for r in batch if r["module"] == key and r["product"] == target]
            require(
                len(rivals)
                == len({(r["seat"], r["limited"]) for r in rivals})
                == 2 * firms,
                "Unbalanced rotation",
            )
            summary = dict(
                shared_orders=shared,
                upgraded=upgraded,
                strategy_shift=shift,
                late_specialists=late,
                module=key,
                product=target,
            )
            for k in winners:
                summary[k + "_wins"] = sum(r in rivals for r in winners[k])
            for k in (
                "mean_score",
                "final",
                "connected",
                "fill",
                "net_income",
                *[
                    k
                    for k in (
                        "departures",
                        "recruitment",
                        "returns",
                        "checked",
                        "overdue",
                        "delivered",
                    )
                    if k in rivals[0]
                ],
                *[k for k in rivals[0] if k.startswith("points_")],
            ):
                summary[k] = round(mean(float(r[k]) for r in rivals), 4)
            if writer is None:
                writer = csv.DictWriter(
                    sys.stdout, fieldnames=summary, lineterminator="\n"
                )
                writer.writeheader()
            writer.writerow(summary)


if __name__ == "__main__":
    if sys.argv[1:] in (["--summary"], ["--summary-four"]):
        summarize(sys.stdin, 4 if sys.argv[1] == "--summary-four" else 6)
        sys.exit(0)
    if sys.argv[1:] not in ([], ["--calibrated"], ["--four-firm"]):
        sys.exit(
            "Use --summary, --summary-four, --calibrated, --four-firm or no option for W9"
        )
    with ProcessPoolExecutor(max_workers=3) as pool:
        writer = None
        scenarios = product(range(6), (False, True), SCENARIOS)
        firms = 4 if sys.argv[1:] == ["--four-firm"] else 6
        if firms == 4:
            scenarios = product(
                range(6),
                (False, True),
                FOUR,
            )
        version = 2 if sys.argv[1:] else 1
        for chunk in pool.map(partial(play, version=version, firms=firms), scenarios):
            if writer is None:
                writer = csv.DictWriter(sys.stdout, fieldnames=chunk[0])
                writer.writeheader()
            writer.writerows(chunk)
            sys.stdout.flush()
