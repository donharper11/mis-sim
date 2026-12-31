"""Instructor workbook from the verified calibration tables."""

from pathlib import Path
import sys
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as col
from scripts.w22_results import aggregate, ST, AB


def make(dest):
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

    tables = aggregate()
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
        "MIS-Sim   /   W20–W22     •     Six firms, ten scored rounds. Target ≥3 points and ≥5 wins. All four intended stacks should finish within one point.",
    )
    ws.column_dimensions["A"].width = 41
    ws.column_dimensions["B"].width = 23
    for i, line in enumerate(
        [
            "Two comparisons pass. Cost Leadership with MES and Customer Intimacy with CRM remain ahead when all rivals prepare.",
            "Differentiation and Focus both score highest with CRM among the four single-specialist choices.",
            "The four intended stacks span 3.830 points. The two strongest intended stacks are 1.097 points apart.",
            "Prepared means full redesign and authority, 80% training, Kingdee ERP, Power BI and premium integration. Focus targets Premium ESS.",
            "Planning vs W19 changes the rule version with identical decisions. The impact ranges from −0.079 to +0.101 index points.",
            "Wins count firm positions. Negative numbers appear in parentheses. Currency is USD millions. These are deterministic simulations.",
            "See Operating results for control cases and KPI contributions for the arithmetic behind each index gap.",
        ],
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
    book.save(dest)
    check = load_workbook(dest, read_only=True)
    assert len(check.sheetnames) == 7 and check["Operating results"].max_row == 61
    check.close()


if __name__ == "__main__":
    make(Path(sys.argv[1]))
