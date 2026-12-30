"""Compare ten-quarter cash and income statements in USD across matched firms."""

import csv
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import accumulate, product
from statistics import mean

from app.transformation.ledger import INCOME_LINES
from scripts.w11_pilot import MODES, PORTFOLIOS, command, decide, output, play, require


def measures(r):
    p = r["payables"]
    sales = p["sales"]

    def cash(category):
        return -sum(
            e["cash_effect"] for e in r["ledger_entries"] if e["category"] == category
        )

    result = {k: r["income_statement"][k] * 1e6 for k in (*INCOME_LINES, "net_income")}
    require(
        abs(
            result["revenue"]
            - sum(result[k] for k in INCOME_LINES[1:])
            - result["net_income"]
        )
        < 0.001,
        "Unbalanced income",
    )
    require(
        r["cash_flow"]["reconciles"] and abs(r["trial_balance_sum"]) < 1e-6,
        "Ledger drift",
    )
    return dict(
        **result,
        retired_savings=r.get("operating_value", {}).get("retired_savings_cents", 0)
        / 100,
        floor_binding=int(
            "economics" in r
            and r["economics"]["floor"] * r["economics"]["reference"]
            > r["economics"]["proposed"] + 1e-9
        ),
        capex=cash("capex_payment") * 1e6,
        pre_financing=(r["cash_flow"]["cfo"] + r["cash_flow"]["cfi"]) * 1e6,
        training=(cash("training") + cash("training_existing")) * 1e6,
        recruitment=cash("recruitment") * 1e6,
        downtime=cash("downtime") * 1e6,
        office=cash("office_services") * 1e6,
        staff=(p["workforce"]["overtime_cents"] + p["workforce"]["staff_cost"]) / 100,
        returns=sales["credit_cents"] / 100,
        shipped=sales["shipped_milli"] / 1000,
        collected=sum(x["amount_cents"] for x in sales["collections"]) / 100,
        saved_hours=p["people"]["saved_minutes"] / 60,
        overdue=sales["overdue_cents"] / 100,
        score_points=100 * r["firm_score"],
    )


def policy(team, mode, t, prior, variant):
    actions, reasons = decide(team, mode, t, prior, variant)
    if variant == "delay" and team == "mixed" and t == 5:
        actions = [a for a in actions if "implementation" not in a]
    if variant == "retire" and t == 7:
        for key, b in prior["implementations"]["books"].items():
            if b["standby"] and b["standby"]["product"] == "legacy":
                actions.append(command(key, "legacy", "retire"))
    return actions, reasons


def run(args):
    version, common, limited, variant = args
    rows = play(
        (0, limited, common, "prepared"),
        variant,
        version=version,
        measures=measures,
        policy=policy,
    )
    return [
        dict(variant=variant, **r)
        for r in rows
        if variant in ("base", "retire") or variant == "hold_" + r["team"]
    ]


def sensitivity(args):
    common, limited, variant = args
    rows = play(
        (0, limited, common, "prepared"),
        variant,
        version=3,
        measures=measures,
        policy=policy,
    )
    team = [x for x in rows if x["team"] == "mixed"]
    require(
        next(x["round"] for x in team if x["orders"] != "legacy")
        == (7 if variant == "delay" else 6),
        "Unexpected deployment",
    )
    return [
        dict(
            common=common,
            limited=limited,
            variant=variant,
            final=round(team[-1]["score_points"], 6),
            net_usd=round(sum(x["net_income"] for x in team), 2),
            cash_usd=round(sum(x["pre_financing"] for x in team), 2),
            connected=sum(x["dispatch_connected"] for x in team),
        )
    ]


def bridge(before, after):
    """Compare cash and accrual changes without counting financing or capex twice."""

    for version, source in ((2, before), (3, after)):
        groups = defaultdict(list)
        for row in csv.DictReader(source):
            groups[row["common"], row["limited"], row["team"], row["variant"]].append(
                row
            )
        require(len(groups) == 24 * (3 if version == 3 else 2), "Incomplete matrix")
        for common, limited, team in product(
            ("False", "True"), ("False", "True"), PORTFOLIOS
        ):
            for choice, control in [("base", "hold_" + team)] + (
                [("retire", "base")] if version == 3 else []
            ):
                a, b = [groups[common, limited, team, k] for k in (choice, control)]
                for rows in (a, b):
                    require(
                        [int(r["round"]) for r in rows] == list(range(1, 11)),
                        "Missing quarter",
                    )

                def delta(k):
                    return [
                        float(x[k]) - float(y[k]) for x, y in zip(a, b, strict=True)
                    ]

                cash = list(accumulate(delta("pre_financing")))
                # Last shortfall plus one quarter. A positive end is required.
                payback = next(
                    (i + 1 for i in range(10) if min(cash[i:]) >= 0 and cash[i] > 0),
                    None,
                )
                fields = (
                    *INCOME_LINES,
                    "net_income",
                    "capex",
                    "pre_financing",
                    "training",
                    "recruitment",
                    "downtime",
                    "office",
                    "staff",
                    "returns",
                    "shipped",
                    "collected",
                    "saved_hours",
                    "retired_savings",
                )
                yield dict(
                    version=version,
                    common=common,
                    limited=limited,
                    team=team,
                    choice=choice,
                    final_gain=round(delta("score_points")[-1], 6),
                    **{k: round(sum(delta(k)), 4) for k in fields},
                    overdue_end=round(delta("overdue")[-1], 2),
                    floor_quarters=sum(int(x["floor_binding"]) for x in a),
                    payback=payback,
                    **{f"cash_R{i}": round(x, 2) for i, x in enumerate(cash, 1)},
                )


def pilot_summary(source):
    groups = defaultdict(list)
    for r in csv.DictReader(source):
        groups[r["common"], r["limited"], r["rotation"], r["mode"], r["team"]].append(r)
    require(len(groups) == 96 * 6, "Incomplete classroom replay")
    for common, limited, rotation, mode in product(
        ("False", "True"), ("False", "True"), map(str, range(6)), MODES
    ):
        scores = {}
        for name in PORTFOLIOS:
            data = groups[common, limited, rotation, mode, name]
            require(
                [int(r["round"]) for r in data] == list(range(1, 11)), "Incomplete firm"
            )
            scores[name] = dict(
                final=float(data[-1]["score"]) * 100,
                average=mean(float(x["score"]) for x in data) * 100,
                income=sum(int(x["net_income_cents"]) for x in data) / 100,
            )

        def leaders(field):
            best = max(x[field] for x in scores.values())
            return "|".join(k for k, x in scores.items() if x[field] == best)

        yield dict(
            common=common,
            limited=limited,
            rotation=rotation,
            mode=mode,
            final_leader=leaders("final"),
            mean_leader=leaders("average"),
            income_leader=leaders("income"),
            rollout_final=round(scores["rollout"]["final"], 5),
            rollout_average=round(scores["rollout"]["average"], 5),
        )


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 3 and args[0] == "--bridge":
        with open(args[1]) as before, open(args[2]) as after:
            output([bridge(before, after)])
    elif args == ["--pilot-summary"]:
        output([pilot_summary(sys.stdin)])
    elif args == ["--scope"]:
        with ProcessPoolExecutor(max_workers=4) as pool:
            output(
                pool.map(
                    sensitivity,
                    product(
                        (False, True),
                        (False, True),
                        ("base", "delay", "standard", "no_hr"),
                    ),
                )
            )
    elif args == ["--pilot"]:
        with ProcessPoolExecutor(max_workers=4) as pool:
            output(
                pool.map(
                    partial(play, version=3),
                    product(range(6), (False, True), (False, True), MODES),
                )
            )
    elif args in (["2"], ["3"]):
        version = int(args[0])
        variants = ["base", *("hold_" + k for k in PORTFOLIOS)]
        if version == 3:
            variants.append("retire")
        with ProcessPoolExecutor(max_workers=6) as pool:
            output(
                pool.map(
                    run, product([version], (False, True), (False, True), variants)
                )
            )
    else:
        sys.exit(
            "Select 2, 3, --scope, --pilot, --pilot-summary or --bridge BEFORE.csv AFTER.csv"
        )
