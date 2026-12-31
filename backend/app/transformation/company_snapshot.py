"""Read-only, versioned snapshots of a team's committed company records."""

import csv
from decimal import Decimal
import hashlib
import io
import json
import zipfile

from app.transformation.company_history import (
    COLUMNS,
    WORKFORCE_COLUMNS,
    STOCK_COLUMNS,
    SALES_COLUMNS,
    PEOPLE_COLUMNS,
    CONTROL_COLUMNS,
    project,
)

LABELS = {
    "ap_controls": "Invoice processing and controls",
    "events": "Transaction history",
    "invoices": "Invoices",
    "payments": "Payments",
    "receipt_history": "Receipt history",
    "round_results": "Round results",
    "stock": "Inventory movements",
    "customer_orders": "Customer orders and shipments",
    "sales_invoices": "Customer invoices",
    "collections": "Customer payments",
    "sales_results": "Sales and receivables",
    "work_tasks": "Invoice tasks",
    "productivity": "Work by department",
    "work_summary": "Finance productivity",
}
SCHEMA = 1


def _json(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        allow_nan=False,
        separators=(",", ":"),
    ).encode("utf-8")


def snapshot(
    records,
    *,
    section_id,
    instance_id,
    team_id,
    started_at,
    pack_digest,
    workforce=None,
    stock=None,
    sales=None,
    people=None,
    control=None,
    opening=None,
    historical=0,
):
    """Bind the visible prefix to its run. Newer closes never enter the ID."""
    data = project(
        records,
        str(team_id),
        workforce=workforce,
        stock=stock,
        sales=sales,
        people=people,
        control=control,
    )
    stock = "stock" in data
    if workforce is None:
        workforce = stock or bool(records and records[0]["payables"]["version"] == 4)
    sales = "sales_results" in data
    people = "work_tasks" in data
    fields = (
        CONTROL_COLUMNS
        if "ap_controls" in data
        else PEOPLE_COLUMNS
        if people
        else SALES_COLUMNS
        if sales
        else STOCK_COLUMNS
        if stock
        else WORKFORCE_COLUMNS
        if workforce
        else COLUMNS
    )
    rounds = data["round_results"]
    if len(rounds) != len(records):
        raise ValueError("Incomplete round history")
    tables = []
    for key, label in LABELS.items():
        if key not in fields:
            continue
        rows = data[key]
        columns = list(fields[key])
        if any(row.keys() != set(columns) for row in rows):
            raise ValueError("Unexpected company fields")
        tables.append(
            dict(key=key, label=label, columns=columns, row_count=len(rows), rows=rows)
        )
    controls = dict(
        closing_cents=rounds[-1]["closing_cents"] if rounds else 0,
        invoice_count=len(data["invoices"]),
        paid_cents=sum(row["paid_cents"] for row in rounds),
    )
    if workforce:
        for key in (
            "accrual_closing_cents",
            "backlog_count",
            "late_count",
            "late_cents",
        ):
            controls[key] = rounds[-1][key] if rounds else 0
    if sales:
        last = data["sales_results"][-1] if rounds else {}
        controls.update(
            receivable_cents=last.get("closing_cents", 0),
            customer_overdue_cents=last.get("overdue_cents", 0),
            open_order_milli=last.get("open_milli", 0),
        )
    result = dict(
        schema_version=6
        if "ap_controls" in data
        else 5
        if people
        else 4
        if sales
        else 3
        if stock
        else 2
        if workforce
        else SCHEMA,
        through_round=len(records) - historical,
        tables=tables,
        controls=controls,
    )
    if historical:
        from .invoice_register import SCALE

        result["history_quarters"] = historical
        result["basis"] = (
            "Periods -3 through 0 are Q1 through Q4 2025 under previous management. "
            "H1–H4 identify their documents. Round 1 begins in 2026. "
            "Opening balances include all outstanding work. Grades begin in Round 1."
        )
        for key, label in (
            ("income_statement", "Income statement"),
            ("balance_sheet", "Balance sheet"),
            ("cash_flow", "Cash flow"),
        ):
            rows = [
                dict(
                    period=r["round"],
                    line={
                        "cfo": "Operating cash flow",
                        "cfi": "Investing cash flow",
                        "cff": "Financing cash flow",
                    }.get(k, k.replace("_", " ").capitalize()),
                    amount_cents=round(value * SCALE),
                )
                for r in records
                for k, value in r[key].items()
                if not isinstance(value, bool)
            ]
            tables.append(
                dict(
                    key=key,
                    label=label,
                    columns=list(rows[0]),
                    row_count=len(rows),
                    rows=rows,
                )
            )
        if any("administration" in r for r in records):
            from . import administration
            tables.extend(administration.tables(records, str(team_id)))
            result["basis"] += (
                " Payroll includes withholding. Employer tax is additional. "
                "Tax payments and overhead show components already in the financial statements."
            )
        if records and "customers" in records[-1]:
            from .customer_value import close, reconciles

            activity = []
            for index, record in enumerate(records):
                if record["round"] <= 0:
                    continue
                expected = close(records[index - 1], record)
                if not reconciles(record["customers"], expected):
                    raise ValueError("Customer history differs from sales or costs")
                activity.extend(expected["activity"])
            if activity:
                tables.append(
                    dict(
                        key="customer_value",
                        label="Customer contribution",
                        columns=list(activity[0]),
                        row_count=len(activity),
                        rows=activity,
                    )
                )
        result["tables"] = tables + (opening or [])
        result["opening"] = len(records) == historical
    elif opening is not None:
        if records:
            raise ValueError("Opening data must be requested separately")
        result["opening"] = True
        result["tables"] = opening
        result["basis"] = (
            "Round 0 uses the original case and initial team assignments. "
            "Benchmark tables reproduce the dashboard scenario without student decisions. "
            "No benchmark transactions are posted to the opening ledger."
        )
    scope = [
        section_id,
        instance_id,
        team_id,
        started_at.isoformat() if started_at else None,
        pack_digest,
    ]
    if people:
        # Match a learner's saved evidence to this team's unchanged historical prefix.
        digest = hashlib.sha256(_json([scope, result["schema_version"]]))
        result["evidence_ids"] = []
        for row in data["work_summary"]:
            groups = [g for g in data["productivity"] if g["period"] == row["period"]]
            digest.update(_json([row, groups]))
            if historical and row["period"] == 0:
                result["opening_evidence_id"] = digest.hexdigest()
            if row["period"] > 0:
                result["evidence_ids"].append(digest.hexdigest())
    result["snapshot_id"] = hashlib.sha256(_json([scope, result])).hexdigest()
    return result


def _cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def _csv(table):
    buf = io.StringIO(newline="")
    out = csv.writer(buf)
    cols = table["columns"]
    out.writerow(cols)
    for row in table["rows"]:
        out.writerow([_cell(row[c]) for c in cols])
    return buf.getvalue().encode("utf-8")


def download(report, table=None):
    """Reproducible CSVs and ZIP, including column names for empty tables."""
    tables = {t["key"]: t for t in report["tables"]}
    if table is not None:
        return _csv(tables[table]), "text/csv", table + ".csv"
    manifest = {k: v for k, v in report.items() if k != "tables"}
    manifest["tables"] = []
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for key, t in tables.items():
            file = key + ".csv"
            payload = _csv(t)
            manifest["tables"].append(
                dict(
                    file=file,
                    columns=t["columns"],
                    row_count=t["row_count"],
                    sha256=hashlib.sha256(payload).hexdigest(),
                )
            )
            z.writestr(
                zipfile.ZipInfo(file), payload, compress_type=zipfile.ZIP_DEFLATED
            )
        z.writestr(
            zipfile.ZipInfo("manifest.json"),
            _json(manifest),
            compress_type=zipfile.ZIP_DEFLATED,
        )
    return (
        buf.getvalue(),
        "application/zip",
        f"company-round-{report['through_round']}-{report['snapshot_id'][:10]}.zip",
    )


def scoped(report, record, scope, info, requested):
    """One team, one application and one historical delivery for UI, CSV and ZIP."""
    from . import implementation as imp
    selected = set(info["tables"])
    tables = [table for table in report["tables"] if table["key"] in selected]
    result = dict(schema_version=report["schema_version"], scope=scope,
                  requested_round=requested, through_round=info["period"], route=info["route"])
    if info["route"] in ("book", "archive"):
        key = info["tables"][0]
        state = record[imp.STATE]
        entry = state["books"][key]
        result["owner"] = entry["owner"]
        rows = state["copies"][key]
        fields = imp.layout(key, entry["owner"])
        if len(rows) != entry["count"] or any(set(row) != set(fields.values()) for row in rows):
            raise ValueError("Invalid register copy")
        total = imp.BOOKS[key].total
        factor = imp.scale(total) if entry["owner"] == "legacy" else 1
        if sum(Decimal(r[fields[total]]) * factor for r in rows) != entry["total"]:
            raise ValueError("Invalid register total")
        tables = [dict(key="local_"+key, label=imp.BOOKS[key].title, columns=list(fields.values()),
                       row_count=len(rows), rows=rows)]
    elif {table["key"] for table in tables} != selected:
        raise ValueError("Missing application table")
    result["tables"] = tables
    result["snapshot_id"] = hashlib.sha256(_json([report["snapshot_id"], result])).hexdigest()
    return result
