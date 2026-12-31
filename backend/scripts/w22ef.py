"""Paired launch and segment trials. Run from backend with argument E, F, controls or rivals."""

import csv
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from math import isclose
from statistics import mean
from scripts.w22_review import commands, competition, opening, STRATEGIES, plan, NAMES
from scripts.w22_results import ROOT

FOCUS = {
    "SCM": (3, "prepared"),
    "SCM+CRM": (3, "with_salesforce"),
    "CRM": (2, "prepared"),
    "MES": (0, "prepared"),
}


def trials(group):
    block, _, _ = json.loads(opening(*([True] * 12)))
    if group == "F":
        for stack in FOCUS:
            targets = [x["key"] for x in block["segments"]]
            if stack in ("SCM", "SCM+CRM"):
                targets.append("undeclared")
            yield from product([group], [stack], targets, range(1, 7))
    elif group == "controls":
        yield from product([group], list(LAUNCH)[1:], ["control"], range(1, 7))
    elif group == "E":
        yield from launch_trials()
    else:
        raise ValueError(group)


def decisions(group, stack, choice, t):
    if group == "controls":
        return [
            a
            for a in launch_orders(stack, "full", t)
            if a.get("buy") != "knowledge"
            and a.get("implementation", {}).get("target") != "knowledge"
        ]
    if group == "E":
        return launch_orders(stack, choice, t)
    j, case = FOCUS[stack]
    result = commands(3, j, case, t)
    for order in result:
        if "strategy" in order:
            if choice == "undeclared":
                order.pop("focus_segment")
            else:
                order["focus_segment"] = choice
    return result


def run(job):
    group, stack, choice, seat = job
    s = competition.section_from_state(*json.loads(opening(*([True] * 12))))
    key = str(seat)
    out = []
    for t in range(1, 11):
        plans = {f.key: plan(STRATEGIES[(int(f.key) - 1) % 4], t) for f in s.teams}
        plans[key] = decisions(group, stack, choice, t)
        r = competition.run_round(s, plans)[key]
        ops = r["ops"]
        sales = r["payables"]["sales"]
        income = r["income_statement"]
        policy = r["operating_value"]["specialist"] or {}
        gate = policy.get("capacity_review", {})
        assert abs(r["trial_balance_sum"]) < 1e-6
        assert all(
            abs(x["residual"]) < 1e-8
            for x in r["bridges"]["share"]["segments"].values()
        )
        assert isclose(r["firm_score"], mean(r["perspectives"].values()), abs_tol=1e-9)
        if group == "F":
            assert r["focus_segment"] == (None if choice == "undeclared" else choice)
        out.append(
            dict(
                stack=stack,
                choice=choice,
                firm=NAMES[seat - 1],
                period=t,
                score=100 * r["firm_score"],
                cumulative=100 * r["cumulative_score"],
                profit=income["net_income"],
                sales=income["revenue"],
                flex=income["flex_cost"],
                cost=income["it_opex"]
                + income["depreciation"]
                + income["change_expense"],
                **{
                    k: r["kpis"][k]
                    for k in (
                        "yield",
                        "fill",
                        "on_time",
                        "forecast_accuracy",
                        "supplier_fill",
                        "nps",
                        "churn",
                    )
                },
                orders=sales["ordered_milli"] / 1000,
                backlog=sales["open_milli"] / 1000,
                production=ops["production"],
                capacity=ops["capacity_effective"],
                input_shortfall=ops["p0_planned"] - ops["p0_limited"],
                dispatch_shortfall=sum(
                    row["reserved_milli"] - row["shipped_milli"]
                    for row in sales["rows"]
                )
                / 1000,
                releases=sum(
                    bool(x.get("commitment", {}).get("released"))
                    for x in r["segment_offers"].values()
                ),
                constraint=gate.get("binding", ""),
                released_share=gate.get("share", ""),
                **{
                    seg + "_" + k: x[k]
                    for seg, x in r["commercial"].items()
                    for k in (
                        "contribution_cents",
                        "penetration",
                        "retained_milli",
                        "offered_milli",
                    )
                },
            )
        )
        assert isclose(
            out[-1]["cumulative"], mean(x["score"] for x in out), abs_tol=1e-8
        )
    return out


def simulate(group):
    jobs = list(trials(group))
    path = ROOT / (
        "w22e-controls.csv" if group == "controls" else f"w22{group.lower()}-rounds.csv"
    )
    with ProcessPoolExecutor(10) as pool, path.with_suffix(".tmp").open("w") as f:
        for n, rows in enumerate(pool.map(run, jobs)):
            if n == 0:
                w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
                w.writeheader()
            w.writerows(rows)
            f.flush()
    path.with_suffix(".tmp").replace(path)


LAUNCH = {
    "Knowledge": (),
    "Knowledge (BI R4)": (),
    "Knowledge+SCM": ("scm_suite",),
    "Knowledge+MES": ("siemens_mes",),
    "Knowledge+SCM+MES": ("scm_suite", "siemens_mes"),
}


def launch_orders(stack, choice, t):
    from scripts.w14e_stacks import buy
    from scripts.w11_pilot import command

    orders = commands(1, 1, "prepared", t)
    for a in orders:
        if "strategy" in a:
            a["assurance_launch"] = choice
        if (
            "implementation" in a
            and a["implementation"]["module"] == "inventory"
            and "scm_suite" in LAUNCH[stack]
        ):
            a["implementation"]["target"] = "scm_suite"
    if t == 2 and stack != "Knowledge":
        orders = [a for a in orders if a.get("buy") != "power_bi"]
    if t == 4 and stack != "Knowledge":
        orders.append(dict(buy("power_bi"), redesign=100, rights=100))
    if t in (2, 3):
        orders += [
            dict(buy(k), redesign=100, rights=100)
            for k in LAUNCH[stack]
            if t == (3 if k == "siemens_mes" else 2)
        ]
    if t == 5 and "siemens_mes" in LAUNCH[stack]:
        orders.append(command("service", "siemens_mes"))
    return orders


def launch_trials():
    return product(["E"], LAUNCH, ["full", "staged", "capacity"], range(1, 7))


def rivals(job):
    """Rotate all six roles. Each strategy gets three alternatives in the same market."""
    shift, focus = job
    roles = [
        ("E", "Knowledge+SCM+MES", "staged"),
        ("E", "Knowledge", "full"),
        ("E", "CRM", "full"),
        ("F", "SCM+CRM", focus),
        ("F", "SCM", focus),
        ("F", "CRM", focus),
    ]
    seats = {str(1 + (i + shift) % 6): r for i, r in enumerate(roles)}
    s = competition.section_from_state(*json.loads(opening(*([True] * 12))))
    results = []
    for t in range(1, 11):
        plans = {
            key: commands(1, 2, "prepared", t)
            if group == "E" and stack == "CRM"
            else decisions(group, stack, ch, t)
            for key, (group, stack, ch) in seats.items()
        }
        rows = competition.run_round(s, plans)
        for key, (group, stack, ch) in seats.items():
            r = rows[key]
            assert abs(r["trial_balance_sum"]) < 1e-6
            assert all(
                abs(x["residual"]) < 1e-8
                for x in r["bridges"]["share"]["segments"].values()
            )
            results.append(
                dict(
                    field=focus,
                    shift=shift,
                    firm=NAMES[int(key) - 1],
                    strategy=group,
                    stack=stack,
                    choice=ch,
                    period=t,
                    score=100 * r["firm_score"],
                    cumulative=100 * r["cumulative_score"],
                    profit=r["income_statement"]["net_income"],
                )
            )
            assert isclose(
                results[-1]["cumulative"],
                mean(x["score"] for x in results if x["firm"] == NAMES[int(key) - 1]),
                abs_tol=1e-8,
            )
    return results


def league():
    block, _, _ = json.loads(opening(*([True] * 12)))
    with ProcessPoolExecutor(8) as pool, (ROOT / "w22ef-rivals.csv").open("w") as f:
        for i, rows in enumerate(
            pool.map(rivals, product(range(6), [s["key"] for s in block["segments"]]))
        ):
            if not i:
                w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
                w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    if sys.argv[1] == "rivals":
        league()
    else:
        simulate(sys.argv[1])
