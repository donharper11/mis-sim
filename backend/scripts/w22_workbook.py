"""Instructor workbook from the verified calibration tables."""

from pathlib import Path
import sys
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as col
from scripts.w22_results import aggregate, ST, AB


def make(dest, *, commercial=False):
    book = Workbook()
    book.remove(book.active)

    def page(title, cols, rows, subtitle):
        ws = book.create_sheet(title)
        ws.sheet_view.showGridLines = False
        ws.freeze_panes = "B5"
        width = max(len(cols), 4)
        for i, v in enumerate((title, subtitle), 1):
            ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=width)
            c = ws.cell(i, 1, v)
            c.font = Font(
                name="Calibri", size=16 if i == 1 else 11, bold=i == 1, color="FFFFFF"
            )
            c.fill = PatternFill("solid", fgColor="14334C" if i == 1 else "106C70")
            c.alignment = Alignment(vertical="center", wrap_text=True, indent=1)
            ws.row_dimensions[i].height = 32 if i == 1 else 42
        ws.append([])
        ws.append(cols)
        for row in rows:
            ws.append(row)
        for j, column in enumerate(cols, 1):
            ln = max(
                [len(column)]
                + [len(row[j - 1]) for row in rows if isinstance(row[j - 1], str)]
            )
            ws.column_dimensions[col(j)].width = max(17, min(68, ln + 6))
        for row in ws.iter_rows(min_row=4):
            for cell in row:
                heading = cell.row == 4
                cell.fill = PatternFill(
                    "solid",
                    fgColor="D5E8EB"
                    if heading
                    else ("F0F5F8" if cell.row % 2 else "FFFFFF"),
                )
                cell.font = Font(
                    name="Calibri",
                    bold=heading or cell.column == 1,
                    color="133950",
                    size=11,
                )
                if isinstance(cell.value, float):
                    cell.number_format = "0.000;[Red](0.000);0.000"
        ws.row_dimensions[4].height = 23
        ws.auto_filter.ref = f"A4:{col(len(cols))}{ws.max_row}"
        return ws

    tables = aggregate("w22ad" if commercial else "w22")
    version = "W22A–D" if commercial else "W20–W22"
    notes = [
        ["Core comparison", "Opponent", "Score gap", "Wins / 6", "Prepared rivals gap"],
    ]
    pairs = tables[1][-1]
    for i, j in enumerate((2, 3, 0, 1)):
        p = pairs[12 * i]
        notes.append([ST[i] + " · " + AB[i], AB[j], p[4], p[5], pairs[12 * i + 3][4]])
    ws = page(
        "Review",
        notes[0],
        notes[1:],
        f"MIS-Sim   /   {version}     •     Six firms, ten scored rounds. Target ≥3 points and ≥5 wins. All four intended stacks should finish within one point.",
    )
    ws.column_dimensions["A"].width = 41
    ws.column_dimensions["B"].width = 23
    scores = [pairs[12 * i][2] for i in range(4)]
    for i, line in enumerate(
        (
            [
                f"{sum(n[2] >= 3 and n[3] >= 5 for n in notes[1:])} of four comparisons clear the threshold. Matched scores span {max(scores)-min(scores):.3f} points.",
                "Use Strategy matrix to compare every specialist under the same strategy. The paired alternative may differ from the strongest competitor.",
                "See Commercial controls for the contribution of each rule, holding investment decisions fixed. Each control repeats the ten rounds.",
                "Segment results show Premium ESS during rounds 5–10. Contribution excludes shared overhead, IT and capital charges.",
                "Prepared firms use full redesign and authority, 80% training, Kingdee ERP, Power BI and premium integration. Focus targets Premium ESS.",
                "Wins count firm positions. Parentheses indicate negative numbers. Currency is USD millions. All trials use simulated companies.",
                "Planning vs W19 includes all changes since W19. The commercial controls isolate the latest changes.",
            ]
            if commercial
            else [
                "Two comparisons pass. Cost Leadership with MES and Customer Intimacy with CRM remain ahead when all rivals prepare.",
                "Differentiation and Focus both score highest with CRM among the four single-specialist choices.",
                "The four intended stacks span 3.830 points. The two strongest intended stacks are 1.097 points apart.",
                "Prepared means full redesign and authority, 80% training, Kingdee ERP, Power BI and premium integration. Focus targets Premium ESS.",
                "Planning vs W19 changes the rule version with identical decisions. The impact ranges from −0.079 to +0.101 index points.",
                "Wins count firm positions. Negative numbers appear in parentheses. Currency is USD millions. These are deterministic simulations.",
                "See Operating results for control cases and KPI contributions for the arithmetic behind each index gap.",
            ]
        ),
        10,
    ):
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=5)
        c = ws.cell(i, 1, line)
        c.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
        c.font = Font(name="Calibri", color="14334C", size=11)
        c.fill = PatternFill("solid", fgColor="E3F3EF" if i % 2 == 0 else "F2F6F9")
        ws.row_dimensions[i].height = 38
    captions = [
        "Bold green marks the highest index in each strategy. All four options include Power BI and ERP.",
        "First minus second. Matched pairs are MES vs CRM for Cost, CRM vs MES for Intimacy, Knowledge vs SCM for Differentiation and SCM vs Knowledge for Focus.",
        "Index by seeded position with the intended application. Comparison uses its paired alternative. Profit totals cover ten rounds.",
        "Six-firm means. Monetary fields cover ten rounds. Percentages, reserve and seasonal share cover R5–10. Prepared includes Power BI.",
        "Each value is the weighted contribution to the ten-round gap between the intended stack and the named control. Filter by strategy and comparison.",
    ]
    for table, caption in zip(tables, captions, strict=True):
        sheet = page(*table, caption)
        if table[0] == "Strategy matrix":
            for i, row in enumerate(table[-1], 5):
                cell = sheet.cell(i, 1 + row.index(max(row[1:])))
                cell.font = Font(name="Calibri", color="FFFFFF", bold=True)
                cell.fill = PatternFill("solid", fgColor="007562")
    # Difference of differences for the specialist and BI on a shared baseline.
    cases = tables[3][-1]
    results = []
    for i, strategy in enumerate(ST):
        selected = {
            r[2]: r for r in cases if r[0] == strategy and r[1] in (AB[i], "None")
        }

        def interaction(k):
            return (
                selected["prepared"][k]
                - selected["no_bi"][k]
                - selected["no_specialist"][k]
                + selected["erp_only"][k]
            )

        results.append(
            [
                strategy,
                AB[i],
                *[
                    selected[name][3]
                    for name in ("erp_only", "no_specialist", "no_bi", "prepared")
                ],
                interaction(3),
                interaction(5),
            ]
        )
    page(
        "Combined effects",
        [
            "Strategy",
            "Specialist",
            "ERP only",
            "ERP and BI",
            "ERP and specialist",
            "All three",
            "Extra points",
            "Extra profit $M",
        ],
        results,
        "Extra effect = all three − ERP and specialist − ERP and BI + ERP only. All include the premium connector. Negative means less than the sum of individual gains.",
    )
    if commercial:
        from statistics import mean
        from scripts.w22_results import read, STRATEGY, APPS

        import json
        from scripts.w22_results import opening

        block, _, _ = json.loads(opening(*([True] * 12)))
        weights = block["kpis"]

        def points(key):
            spec = weights[key]
            group = spec["perspective"]
            return (
                100
                * block["perspectives"][group]
                * spec["weight"]
                / sum(
                    v["weight"] for v in weights.values() if v["perspective"] == group
                )
            )

        credit = []
        for version in ("w22", "w22ad"):
            raw = read(version + "-rounds.csv")
            for i, st in enumerate(STRATEGY):
                crm = [
                    r
                    for r in raw
                    if r["strategy"] == st
                    and r["app"] == "salesforce"
                    and r["case"] == "prepared"
                ]
                base = [
                    r
                    for r in raw
                    if r["strategy"] == st and r["case"] == "no_specialist"
                ]
                assert len(crm) == 60 and all(
                    (x["firm"], x["period"]) == (y["firm"], y["period"])
                    for x, y in zip(crm, base, strict=True)
                )

                def difference(k):
                    return mean(
                        float(x[k]) - float(y[k])
                        for x, y in zip(crm, base, strict=True)
                    )

                parts = {k: points(k) * difference("idx_" + k) for k in weights}
                assert abs(sum(parts.values()) - difference("score")) < 1e-8
                credit.append(
                    [
                        version.upper(),
                        ST[i],
                        difference("score"),
                        10 * difference("net_income"),
                        10 * difference("revenue"),
                        *[
                            parts[k]
                            for k in (
                                "nps",
                                "churn",
                                "op_margin",
                                "share",
                                "fill",
                                "on_time",
                            )
                        ],
                    ]
                )
        page(
            "CRM audit",
            [
                "Version",
                "Strategy",
                "Index change",
                "Profit $M",
                "Revenue $M",
                "NPS points",
                "Churn points",
                "Margin points",
                "Share points",
                "Fill points",
                "On time points",
            ],
            credit,
            "Salesforce added to ERP, BI and integration. Mean ten-round change over six firms. Selected KPI contributions use the unchanged scorecard weights. Other measures also affect the total.",
        )
        raw = read("w22ad-controls.csv")
        labels = dict(
            A="Service evidence",
            B="Product releases",
            C="Niche renewal priority",
            D="Adaptive forecasting",
        )
        rows = []
        assert len(raw) == 60
        for p, st in dict.fromkeys((r["package"], r["strategy"]) for r in raw):
            group = [r for r in raw if r["strategy"] == st and r["package"] == p]
            assert len({r["firm"] for r in group}) == 6
            if p == "C":
                assert st == STRATEGY[3]

            def delta(key):
                return mean(float(r[key]) for r in group)

            rows.append(
                [
                    labels[p],
                    ST[STRATEGY.index(st)],
                    AB[APPS.index(group[0]["app"])],
                    delta("score"),
                    delta("net_income"),
                    delta("revenue"),
                    delta("forecast_accuracy") * 100,
                    delta("on_time") * 100,
                    delta("fill") * 100,
                    delta("nps"),
                    delta("churn") * 100,
                ]
            )
        page(
            "Commercial controls",
            [
                "Mechanism",
                "Strategy",
                "Application",
                "Index change",
                "Profit $M",
                "Revenue $M",
                "Forecast pp",
                "On time pp",
                "Fill pp",
                "NPS change",
                "Churn pp",
            ],
            rows,
            "Enabled minus disabled, averaged over six firms. Service evidence runs against W22. Each other row removes one rule from W22A–D. Rate changes are percentage points.",
        )
        raw = read("w22ad-rounds.csv")
        rows = []
        for st, app, c in dict.fromkeys(
            (r["strategy"], r["app"], r["case"]) for r in raw if r["target_share"]
        ):
            group = [
                r
                for r in raw
                if r["strategy"] == st
                and r["app"] == app
                and r["case"] == c
                and int(r["period"]) >= 5
            ]
            assert len(group) == 36

            def total(key):
                return sum(float(r[key]) for r in group)

            rows.append(
                [
                    ST[STRATEGY.index(st)],
                    AB[APPS.index(app)] if app in APPS else "None",
                    c,
                    total("target_contribution") / 6,
                    total("target_share") * 100 / 36,
                    total("target_kept") * 100 / total("target_offered")
                    if total("target_offered")
                    else None,
                    total("releases"),
                    total("priced"),
                ]
            )
        page(
            "Segment results",
            [
                "Strategy",
                "Application",
                "Scenario",
                "Contribution $M",
                "Share %",
                "Renewed %",
                "Releases",
                "With premium",
            ],
            rows,
            "R5–10 Premium ESS contribution per firm, mean share and volume-weighted renewals. Release counts cover all segments across six firms and count each quarter offered.",
        )
    book.save(dest)
    check = load_workbook(dest, read_only=True)
    assert (
        len(check.sheetnames) == (10 if commercial else 7)
        and check["Operating results"].max_row == 61
    )
    check.close()


if __name__ == "__main__":
    make(Path(sys.argv[1]), commercial="--commercial" in sys.argv)
