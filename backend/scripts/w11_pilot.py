"""Run independent six-team classrooms with four matched rollout policies."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

from app.simulation.content import load_runtime_pack
from app.transformation import (
    company_history,
    handover,
    implementation,
    operations,
    score_evidence,
)
from app.transformation.competition import (
    run_round,
    section_from_state,
    section_to_state,
)
from app.transformation.implementation_evidence import observe
from scripts.e6_calibration import PACK, require

# Each team receives only its own previous close. No opponent or future data.
PORTFOLIOS = {
    "cost": ("cost_leadership", "kingdee", None, None),
    "customer": ("customer_supplier_intimacy", "salesforce", None, None),
    "supply": ("differentiation", "kingdee", "scm_suite", None),
    "people": ("focus_strategy", "kingdee", None, "workday"),
    "mixed": ("customer_supplier_intimacy", "hubspot", "scm_suite", "workday"),
    "rollout": ("customer_supplier_intimacy", "salesforce", "scm_suite", None),
}
MODES = ("neglect", "mapping", "repair", "prepared")


def command(module, target, choice="activate", broken=False):
    mapping = {}
    if choice == "test":
        fields = implementation.BOOKS[module].mapped
        mapping = {f: f for f in fields}
        if broken:
            mapping[fields[0]] = fields[1]
    return dict(
        implementation=dict(
            module=module, target=target, choice=choice, mapping=mapping
        )
    )


def decide(team, mode, t, prior, variant="base"):
    if variant in ("hold", "hold_" + team):
        return [], []
    _, orders, inventory, hr = PORTFOLIOS[team]
    if team == "mixed" and variant == "no_hr":
        hr = None
    rushed = team == "rollout" and mode != "prepared"
    actions = []
    reasons = []

    def buy(target, **addons):
        actions.append(
            dict(
                buy=target,
                train=0.1 if rushed else (1.0 if team == "rollout" else 0.8),
                addons=addons,
            )
        )

    if t == 1:
        buy("kingdee", automation=100)
        if rushed:
            actions.append(dict(ap_staff="lean"))
    if t == 2:
        if team == "cost":
            buy("cloud", security=100)
        if orders != "kingdee":
            buy(orders)
        if inventory:
            buy(inventory)
        if hr:
            buy(hr)
    if t == 3:
        buy(
            "integration",
            integration=100
            if team == "supply" or (team == "mixed" and variant != "standard")
            else 0,
        )
        actions.append(dict(ap_parallel="kingdee"))
    if t == 4:
        actions.extend([dict(ap_transfer="kingdee"), command("service", "integration")])
        if team == "people":
            buy("collab")
    if t == 6 and team == "people":
        actions.append(command("service", "collab"))
    if prior:
        m = observe(prior)
        books = prior["implementations"]["books"]
        if not rushed and m["backlog"] > 0:
            actions.append(dict(ap_staff="support"))
            reasons.append("AP backlog")
        if (
            t >= 5
            and team == "cost"
            and m["ar_overdue_cents"] > 0
            and prior["payables"]["sales"]["policy"] == "standard"
        ):
            actions.append(dict(collections="followup"))
            reasons.append("late customers")
        if t >= 5:
            targets = {"orders": orders, "inventory": inventory, "employees": hr}
            if team in ("mixed", "cost", "supply"):
                targets["receivables"] = "kingdee"
            for key, target in targets.items():
                if not target or books[key]["owner"] == target:
                    continue
                trial = books[key]["trial"]
                if trial and trial["issues"]:
                    if mode == "neglect":
                        continue
                    reasons.append("correct mapping")
                    actions.append(command(key, target, "test"))
                    if (
                        mode == "repair"
                        and m["seat_coverage"] is not None
                        and m["seat_coverage"] < 0.7
                    ):
                        actions.extend(
                            dict(existing_training=k, train=1)
                            for k in ("kingdee", orders, inventory, "integration")
                        )
                        reasons.append("low training")
                    if mode == "repair":
                        actions.append(dict(ap_staff="support"))
                elif trial:
                    reasons.append("clean " + key)
                    actions.append(command(key, target, "deploy"))
                else:
                    actions.append(
                        command(key, target, "test", rushed and key == "orders")
                    )
        if t == 8 and team != "rollout" and m["adoption"] < 0.85:
            actions.append(dict(existing_training=hr or inventory or orders, train=1))
            reasons.append("low adoption")
    return actions, reasons


def play(args, variant="base", *, version=2, measures=None, policy=decide):
    rotation, limited, common, mode = args
    raw = load_runtime_pack(PACK).transformation
    c = operations.configure(
        raw,
        operations.CONTROL_PROFILE,
        enterprise=True,
        implementation=version,
        limited=limited,
    )
    seats = {str(i + 1): tuple(PORTFOLIOS)[(i + rotation) % 6] for i in range(6)}
    specs = [
        dict(
            key=k,
            name=name,
            strategy="cost_leadership" if common else PORTFOLIOS[name][0],
            objectives=[],
        )
        for k, name in seats.items()
    ]
    state, h = handover.generate(c, specs)
    s = section_from_state(dict(c["competition"], legacy_year=True), state, h)
    rows = []
    for t in range(1, 11):
        plans = {
            f.key: policy(
                seats[f.key], mode, t, f.records[-1] if t > 1 else None, variant
            )
            for f in s.teams
        }
        cmds = {k: v[0] for k, v in plans.items()}
        if t == 7:
            restart = section_from_state(
                s.pack,
                json.loads(json.dumps(section_to_state(s))),
                records_by_team={f.key: list(f.records) for f in s.teams},
            )
            replay = run_round(restart, cmds)
        reports = run_round(s, cmds)
        if t == 7:
            require(replay == reports, "Recovery checkpoint drift")
        for f in s.teams:
            r = reports[f.key]
            score_evidence.audit(s, f, [(x["round"], x) for x in f.records])
            m = observe(r)
            owners = {k: v["owner"] for k, v in r["implementations"]["books"].items()}
            name = seats[f.key]
            if name == "rollout" and variant not in ("hold", "hold_rollout"):
                cutover = {"prepared": 6, "mapping": 7, "repair": 7, "neglect": 11}[
                    mode
                ]
                require(
                    owners["orders"] == ("legacy" if t < cutover else "salesforce"),
                    "Unexpected order owner",
                )
                if t == 5:
                    require(
                        bool(m["mapping_errors"]) == (mode != "prepared"),
                        "Mapping test drift",
                    )
            rows.append(
                dict(
                    rotation=rotation,
                    limited=limited,
                    common=common,
                    mode=mode,
                    seat=f.key,
                    team=name,
                    strategy=r["strategy"],
                    decisions=json.dumps(cmds[f.key], sort_keys=True),
                    reason="|".join(plans[f.key][1]),
                    **owners,
                    **m,
                    **(measures(r) if measures else {}),
                )
            )
    for f in s.teams:
        company_history.project(f.records, f.key)
    return rows


def sensitivity(args):
    rotation, limited, common, variant = args
    return [
        dict(variant=variant, **r)
        for r in play((rotation, limited, common, "prepared"), variant)
    ]


def summarize(main, extra, hold):
    """Validate paired classrooms before aggregating over six seat rotations."""
    rooms = {}
    for source, variants in (
        (main, MODES),
        (extra, ("standard", "no_hr")),
        (hold, ("hold",)),
    ):
        for r in csv.DictReader(source):
            case = r.get("variant", r["mode"])
            require(
                case in variants
                and r["mode"] == (case if case in MODES else "prepared"),
                "Invalid pilot arm",
            )
            rotation = int(r["rotation"])
            seat = int(r["seat"])
            require(
                1 <= seat <= 6
                and tuple(PORTFOLIOS)[(seat - 1 + rotation) % 6] == r["team"],
                "Seat mismatch",
            )
            room = rooms.setdefault((r["common"], r["limited"], rotation, case), {})
            rows = room.setdefault(r["team"], [])
            require(int(r["round"]) == len(rows) + 1, "Missing or repeated close")
            rows.append(r)
    flags = ("False", "True")
    cases = (*MODES, "standard", "no_hr", "hold")
    require(len(rooms) == 168, "Incomplete pilot")
    batches = {}
    for common, limited, i, case in product(flags, flags, range(6), cases):
        room = rooms[common, limited, i, case]
        require(
            set(room) == set(PORTFOLIOS) and all(len(v) == 10 for v in room.values()),
            "Missing team history",
        )
        if case in ("repair", "mapping"):
            for name, rows in room.items():
                baseline = rooms[common, limited, i, "neglect"][name]
                require(
                    all(
                        {k: v for k, v in a.items() if k != "mode"}
                        == {k: v for k, v in b.items() if k != "mode"}
                        for a, b in zip(rows[:5], baseline[:5], strict=True)
                    ),
                    "Unmatched pre-repair history",
                )
        results = {}
        for name, rows in room.items():
            last = rows[-1]

            def avg(field, window=rows):
                return mean(float(x[field]) for x in window)

            results[name] = dict(
                final=100 * float(last["score"]),
                mean_score=100 * avg("score"),
                net_usd=sum(int(x["net_income_cents"]) for x in rows) / 100,
                training_usd=sum(int(x["training_cents"]) for x in rows) / 100,
                project_usd=sum(int(x["project_cents"]) for x in rows) / 100,
                adoption=float(last["adoption"]),
                coverage=float(last["seat_coverage"] or 0),
                connected=sum(x["dispatch_connected"] == "True" for x in rows[5:]),
                fill=avg("fill", rows[5:]),
                timely=avg("on_time", rows[5:]),
                backlog=sum(int(x["backlog"]) for x in rows),
                overdue_usd=avg("ar_overdue_cents", rows[5:]) / 100,
                **{
                    k: 100 * float(last[k])
                    for k in ("financial", "customer", "internal", "learning")
                },
            )
        for field in ("final", "mean_score", "net_usd"):
            best = max(x[field] for x in results.values())
            tied = sum(x[field] == best for x in results.values())
            for x in results.values():
                x[field + "_wins"] = int(x[field] == best) / tied
        for name, result in results.items():
            batches.setdefault((common, limited, case, name), []).append(result)
    for (common, limited, case, name), rows in batches.items():
        require(len(rows) == 6, "Unbalanced seats")
        yield dict(
            common=common,
            limited=limited,
            case=case,
            team=name,
            **{
                k: round(
                    sum(r[k] for r in rows)
                    if k.endswith("_wins")
                    else mean(r[k] for r in rows),
                    6,
                )
                for k in rows[0]
            },
        )


def unilateral(args):
    common, limited, name = args
    rows = play((0, limited, common, "prepared"), "hold_" + name)
    focal = [x for x in rows if x["team"] == name]
    require(
        len(focal) == 10 and all(x["decisions"] == "[]" for x in focal),
        "Unexpected investment",
    )
    return [
        dict(
            common=common,
            limited=limited,
            team=name,
            final=100 * focal[-1]["score"],
            mean_score=100 * mean(r["score"] for r in focal),
            net_usd=sum(r["net_income_cents"] for r in focal) / 100,
        )
    ]


def compare(main, unilateral_rows):
    invested = [
        r
        for r in csv.DictReader(main)
        if r["rotation"] == "0" and r["mode"] == "prepared"
    ]
    expected = set(product(("True", "False"), ("True", "False"), PORTFOLIOS))
    keys = ("common", "limited", "team")
    for r in csv.DictReader(unilateral_rows):
        expected.remove(tuple(r[k] for k in keys))
        match = [x for x in invested if all(x[k] == r[k] for k in keys)]
        require(
            [int(x["round"]) for x in match] == list(range(1, 11)), "Invalid comparator"
        )
        yield dict(
            **r,
            final_gain=round(100 * float(match[-1]["score"]) - float(r["final"]), 6),
            mean_gain=round(
                100 * mean(float(x["score"]) for x in match) - float(r["mean_score"]), 6
            ),
            net_gain_usd=round(
                sum(int(x["net_income_cents"]) for x in match) / 100
                - float(r["net_usd"]),
                2,
            ),
        )
    require(not expected, "Missing individual controls")


def output(chunks):
    writer = None
    for rows in chunks:
        for row in rows:
            if writer is None:
                writer = csv.DictWriter(sys.stdout, fieldnames=row, lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
        sys.stdout.flush()


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 4 and args[0] == "--summary":
        with open(args[1]) as main, open(args[2]) as extra, open(args[3]) as hold:
            output([summarize(main, extra, hold)])
    elif len(args) == 3 and args[0] == "--compare":
        with open(args[1]) as main, open(args[2]) as individual:
            output([compare(main, individual)])
    elif args == ["--unilateral"]:
        with ProcessPoolExecutor(max_workers=6) as pool:
            output(
                pool.map(unilateral, product((False, True), (False, True), PORTFOLIOS))
            )
    elif args == ["--smoke"]:
        output(play((0, True, False, mode)) for mode in MODES)
    elif args in ([], ["--sensitivity"], ["--hold"]):
        extra = bool(args)
        jobs = product(
            range(6),
            (False, True),
            (False, True),
            ("hold",)
            if args == ["--hold"]
            else ("standard", "no_hr")
            if extra
            else MODES,
        )
        with ProcessPoolExecutor(max_workers=6) as pool:
            output(pool.map(sensitivity if extra else play, jobs))
    else:
        sys.exit(
            "Use no arguments, --compare MAIN.csv INDIVIDUAL.csv, --unilateral, --smoke, --sensitivity, --hold or --summary MAIN.csv EXTRA.csv HOLD.csv"
        )
