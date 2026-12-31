"""Reconcile trial coverage, prior checkpoints and cumulative scores before publication."""

from collections import defaultdict
from math import isclose
from statistics import mean
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from scripts.w22_results import ROOT, read
from scripts.w22ef import trials, NAMES, opening
import json


def group(file, keys):
    result = defaultdict(list)
    for r in read(file):
        series = result[tuple(r[k] for k in keys)]
        series.append(r)
        assert len(series) == int(r["period"])
        assert isclose(
            float(r["cumulative"]),
            mean(float(v["score"]) for v in series),
            abs_tol=1e-8,
        )
    assert all(len(x) == 10 for x in result.values())
    return result


def avg(rows, k, start=1):
    return mean(float(x[k]) for x in rows if int(x["period"]) >= start)


def total(rows, k, start=1):
    return sum(float(x[k]) for x in rows if int(x["period"]) >= start)


def make():
    b, _, h = json.loads(opening(*([True] * 12)))
    labels = {s["key"]: s["name"] for s in b["segments"]}
    keys = ("stack", "choice", "firm")
    E = group("w22e-rounds.csv", keys)
    F = group("w22f-rounds.csv", keys)
    C = group("w22e-controls.csv", keys)
    for name, records in (("E", E), ("F", F), ("controls", C)):
        assert set(records) == {(a, c, NAMES[i - 1]) for _, a, c, i in trials(name)}
    prior = group("w22ad-rounds.csv", ("strategy", "app", "case", "firm"))
    for f in NAMES:
        for table, st, stack, ch, app, case in [
            (E, "differentiation", "Knowledge", "full", "knowledge", "prepared"),
            (E, "differentiation", "Knowledge", "staged", "knowledge", "staged"),
            (F, "focus_strategy", "SCM", "premium_ess", "scm_suite", "prepared"),
            (
                F,
                "focus_strategy",
                "SCM+CRM",
                "premium_ess",
                "scm_suite",
                "with_salesforce",
            ),
            (F, "focus_strategy", "CRM", "premium_ess", "salesforce", "prepared"),
            (F, "focus_strategy", "MES", "premium_ess", "siemens_mes", "prepared"),
        ]:
            for x, y in zip(table[stack, ch, f], prior[st, app, case, f], strict=True):
                assert all(
                    isclose(float(x[a]), float(y[d]), abs_tol=1e-8)
                    for a, d in [
                        ("score", "score"),
                        ("sales", "revenue"),
                        ("profit", "net_income"),
                    ]
                )
    wb = Workbook()
    wb.remove(wb.active)

    def page(title, note, headers, rows):
        ws = wb.create_sheet(title)
        ws.sheet_view.showGridLines = False
        ws.freeze_panes = "C5"
        for i, text in enumerate([title, note], 1):
            ws.merge_cells(
                start_row=i, start_column=1, end_row=i, end_column=len(headers)
            )
            cell = ws.cell(i, 1, text)
            cell.font = Font(color="FFFFFF", bold=i == 1, size=15 if i == 1 else 11)
            cell.fill = PatternFill("solid", fgColor="173450" if i == 1 else "006C70")
            cell.alignment = Alignment(indent=1, wrap_text=True, vertical="center")
            ws.row_dimensions[i].height = 36
        ws.append([])
        ws.append(headers)
        for row in rows:
            ws.append(row)
        for j, key in enumerate(headers, 1):
            ws.column_dimensions[get_column_letter(j)].width = max(
                16,
                len(key) + 4,
                *[len(r[j - 1]) + 4 for r in rows if isinstance(r[j - 1], str)],
            )
        for row in ws.iter_rows(min_row=4):
            for cell in row:
                cell.fill = PatternFill(
                    "solid",
                    fgColor="D2E9E9"
                    if cell.row == 4
                    else "F1F6FA"
                    if cell.row % 2
                    else "FFFFFF",
                )
                cell.font = Font(color="16354C", bold=cell.row == 4 or cell.column == 1)
                if isinstance(cell.value, float):
                    cell.number_format = "0.000;[Red](0.000);0.000"
        ws.auto_filter.ref = f"A4:{get_column_letter(len(headers))}{ws.max_row}"

    for table, title in ((E, "Launch results"), (F, "Focus results")):
        data = []
        for a, c in dict.fromkeys((a, c) for a, c, _ in table):
            rows = [x for f in NAMES for x in table[a, c, f]]
            data.append(
                [
                    a,
                    labels.get(c, c),
                    avg(rows, "score"),
                    *[total(rows, k) / 6 for k in ("profit", "sales", "flex")],
                    *[
                        100 * avg(rows, k, 5)
                        for k in ("fill", "on_time", "supplier_fill", "yield")
                    ],
                    avg(rows, "input_shortfall", 5),
                    avg(rows, "dispatch_shortfall", 5),
                    sum(x["constraint"] == "materials" for x in rows),
                    int(total(rows, "releases")),
                ]
            )
        page(
            title,
            "Six firms. Cumulative index and financial totals cover ten rounds. Rates and mean shortfalls cover rounds 5–10. Material limits count launch reviews. Releases count segment-quarter offers.",
            [
                "Specialists",
                "Decision",
                "Index",
                "Profit $M",
                "Sales $M",
                "Flex $M",
                "Fill %",
                "On time %",
                "Supplier fill %",
                "Yield %",
                "Input gap units",
                "Dispatch gap units",
                "Material limits",
                "Releases",
            ],
            data,
        )
    data = []
    for a, ch in dict.fromkeys(
        (a, ch) for a, ch, _ in E if (a, "control", NAMES[0]) in C
    ):
        pairs = [(E[a, ch, f], C[a, "control", f]) for f in NAMES]
        diffs = [avg(x, "score") - avg(y, "score") for x, y in pairs]
        data.append(
            [
                a,
                ch,
                mean(diffs),
                sum(x > 0 for x in diffs),
                min(diffs),
                max(diffs),
                mean(total(x, "profit") - total(y, "profit") for x, y in pairs),
            ]
        )
    page(
        "Knowledge effect",
        "With Knowledge minus the same investment plan without Knowledge. All other applications retain the same purchase dates, training and configuration.",
        [
            "Portfolio",
            "Launch",
            "Index change",
            "Wins of 6",
            "Worst change",
            "Best change",
            "Profit change $M",
        ],
        data,
    )
    data = []
    detail = []
    for a in ("SCM", "SCM+CRM"):
        for i, f in enumerate(NAMES, 1):
            base = F[a, "undeclared", f]
            inherited = h[str(i)]
            reach = max(
                labels, key=lambda k: sum(x["demand_by_segment"][k] for x in inherited)
            )
            scored = {k: avg(F[a, k, f], "score") for k in labels}
            profits = {k: total(F[a, k, f], "profit") for k in labels}
            best = max(scored, key=scored.get)
            rich = max(profits, key=profits.get)
            data.append(
                [
                    a,
                    f,
                    labels[reach],
                    labels[best],
                    scored[best],
                    labels[rich],
                    profits[rich],
                    scored[best] - scored["premium_ess"],
                    profits[rich] - profits["premium_ess"],
                    scored[reach] - scored["premium_ess"],
                    profits[reach] - profits["premium_ess"],
                ]
            )
            for k in labels:
                r = F[a, k, f]

                def rate(rows):
                    offers = total(rows, k + "_offered_milli", 5)
                    return (
                        100 * total(rows, k + "_retained_milli", 5) / offers
                        if offers
                        else None
                    )

                detail.append(
                    [
                        a,
                        f,
                        labels[k],
                        scored[k],
                        profits[k],
                        scored[k] - avg(base, "score"),
                        profits[k] - total(base, "profit"),
                        (
                            total(r, k + "_contribution_cents", 5)
                            - total(base, k + "_contribution_cents", 5)
                        )
                        / 1e8,
                        100
                        * (
                            avg(r, k + "_penetration", 5)
                            - avg(base, k + "_penetration", 5)
                        ),
                        rate(r),
                        rate(base),
                    ]
                )
    page(
        "Firm choices",
        "Best choices use hindsight. Largest inherited volume is available before the simulation. Changes compare each policy with Premium ESS. All figures cover ten scored rounds.",
        [
            "Systems",
            "Company",
            "Largest inherited volume",
            "Best index segment",
            "Index",
            "Best profit segment",
            "Profit $M",
            "Best index gain",
            "Best profit gain $M",
            "Inherited index gain",
            "Inherited profit gain $M",
        ],
        data,
    )
    page(
        "Target economics",
        "Changes versus the same company and portfolio with no declared niche. Segment contribution, share and renewal volumes cover rounds 5–10. Company profit and index cover all rounds.",
        [
            "Systems",
            "Company",
            "Target",
            "Index",
            "Profit $M",
            "Index change",
            "Profit change $M",
            "Contribution change $M",
            "Share change pp",
            "Renewed %",
            "Base renewed %",
        ],
        detail,
    )
    rivals = group("w22ef-rivals.csv", ("field", "strategy", "stack", "firm"))
    assert len(rivals) == 144
    data = []
    for k, st, a in dict.fromkeys((k, st, a) for k, st, a, _ in rivals):
        r = [x for f in NAMES for x in rivals[k, st, a, f]]
        data.append(
            [
                labels[k],
                "Differentiation" if st == "E" else "Focus",
                a,
                avg(r, "score"),
                total(r, "profit") / 6,
            ]
        )
    page(
        "Prepared rivals",
        "Each field rotates six roles through every starting firm. Differentiation uses a staged launch with all three specialists and a full launch otherwise. Focus teams share a target.",
        ["Focus field", "Strategy", "Systems", "Index", "Profit $M"],
        data,
    )
    dest = ROOT / "MIS-Sim-W22EF.xlsx"
    wb.save(dest)
    check = load_workbook(dest, read_only=True)
    assert [x.max_row - 4 for x in check] == [15, 18, 12, 12, 48, 24]
    check.close()


if __name__ == "__main__":
    make()
