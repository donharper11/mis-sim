"""Repeat W12 comparisons with payroll, delay and queue evidence."""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product

from app.transformation.department_work import delay
from scripts.w11_pilot import MODES, PORTFOLIOS, command, decide, output, play, require
from scripts.w12_economics import measures


def evidence(r):
    queues = r["administration"]["department_work"]

    def total(field):
        return sum(x[field] for x in queues.values())

    require(
        total("opening_minutes") + total("new_minutes")
        == total("completed_minutes") + total("closing_minutes"),
        "Work imbalance",
    )
    return dict(
        **measures(r),
        department_saved=total("saved_minutes") / 60,
        department_overtime=total("overtime_minutes") / 60,
        contracts=total("temporary_staff"),
        labor_usd=(total("temporary_cents") + total("overtime_cents")) / 100,
        queued=total("closing_minutes") / 60,
        next_delay=delay(queues),
        **{name + "_hours": q["saved_minutes"] / 60 for name, q in queues.items()},
    )


def run(args):
    common, limited, variant = args
    rows = play((0, limited, common, "prepared"), variant, version=4, measures=evidence)
    return [
        dict(variant=variant, **r)
        for r in rows
        if variant == "base" or variant == "hold_" + r["team"]
    ]


def summarize(source):
    rows = list(csv.DictReader(source))
    require(len(rows) == 480, "Incomplete capacity comparison")
    for common, limited, name in product(
        ("False", "True"), ("False", "True"), PORTFOLIOS
    ):
        pair = [
            [
                r
                for r in rows
                if (r["common"], r["limited"], r["team"], r["variant"])
                == (common, limited, name, v)
            ]
            for v in ("base", "hold_" + name)
        ]
        for data in pair:
            require(
                [int(x["round"]) for x in data] == list(range(1, 11)), "Missing close"
            )
        live, hold = pair

        def total(data, k):
            return sum(float(x[k]) for x in data)

        def delta(k):
            return round(total(live, k) - total(hold, k), 3)

        yield dict(
            common=common,
            limited=limited,
            team=name,
            score_gain=round(
                float(live[-1]["score_points"]) - float(hold[-1]["score_points"]), 5
            ),
            net_gain=delta("net_income"),
            cash_gain=delta("pre_financing"),
            saved_hours=delta("department_saved"),
            overtime_change=delta("department_overtime"),
            contracts_change=delta("contracts"),
            labor_change_usd=delta("labor_usd"),
            delay_change=sum(int(r["next_delay"]) for r in live[:-1])
            - sum(int(r["next_delay"]) for r in hold[:-1]),
            closing_hours=round(float(live[-1]["queued"]), 2),
            control_closing_hours=round(float(hold[-1]["queued"]), 2),
            **{k: delta(k) for k in live[0] if k.endswith("_hours") and k[0].isupper()},
        )


TOOLS = ("knowledge", "collab", "process_automation_kit", "power_bi")


def tool_policy(team, mode, t, prior, variant):
    actions, reasons = decide(team, mode, t, prior, variant)
    if team == "cost":
        if t == 1:
            actions.append(
                dict(objectives=["operational_excellence", "improved_decision_making"])
            )
        if t == 4:
            actions.extend(dict(buy=k, train=1) for k in TOOLS)
        if t == 5:
            targets = (
                TOOLS
                if variant in ("all", "offline")
                else [variant]
                if variant in TOOLS
                else []
            )
            actions.extend(command("service", k) for k in targets)
            if variant == "offline":
                actions.append(dict(guide_access="offline"))
    return actions, reasons


def tools_run(variant):
    rows = play(
        (0, False, False, "prepared"),
        variant,
        version=4,
        policy=tool_policy,
        measures=evidence,
    )
    for x in rows:
        if x["team"] == "cost":
            yield dict(
                variant=variant,
                quarter=x["round"],
                supplier_minutes_saved=x["saved_minutes"],
                manual_hours=round(
                    sum(q["manual_minutes"] for q in x["department_work"].values())
                    / 60,
                    3,
                ),
                **{
                    k: round(x[k], 3)
                    for k in (
                        "department_saved",
                        "department_overtime",
                        "labor_usd",
                        "contracts",
                        "queued",
                        "next_delay",
                        "net_income",
                        "score_points",
                    )
                },
            )


def trial(variant):
    return list(tools_run(variant))


if __name__ == "__main__":
    args = sys.argv[1:]
    flags = (False, True)
    if args == ["--tools"]:
        with ProcessPoolExecutor(max_workers=4) as pool:
            output(pool.map(trial, ("idle", *TOOLS, "all", "offline")))
    elif args == ["--summary"]:
        output([summarize(sys.stdin)])
    elif args == ["--pilot"]:
        with ProcessPoolExecutor(max_workers=5) as pool:
            output(
                pool.map(
                    partial(play, version=4), product(range(6), flags, flags, MODES)
                )
            )
    elif not args:
        with ProcessPoolExecutor(max_workers=4) as pool:
            output(
                pool.map(
                    run,
                    product(flags, flags, ["base", *("hold_" + k for k in PORTFOLIOS)]),
                )
            )
    else:
        sys.exit("Use --summary, --tools, --pilot or no arguments")
