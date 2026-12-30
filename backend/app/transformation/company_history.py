"""Student-visible closed company records, derived without changing simulation state.

The caller selects one run and its closed prefix. This layer checks team identity,
document references, period order and controls, then copies only named fields.
Amounts are cents, quantities thousandths. Event amounts have different meanings
by type (invoice recognition, payment, or balance moved). Never sum across types.
"""

import math
import re

from . import (
    ap_capacity,
    erp_routes,
    invoice_controls,
    invoice_register,
    periods,
    physical_stock,
    productivity,
    purchasing,
    work_analysis,
)
from . import (
    sales as customer_sales,
)

COLUMNS = {
    "invoices": (
        "round_no",
        "invoice_id",
        "order_id",
        "receipt_id",
        "supplier",
        "record_system",
        "actor",
        "receipt_path",
        "interruption",
        "first_pass",
        "staff_minutes",
        "billed_cents",
        "recognized_cents",
        "due_date",
    ),
    "payments": (
        "round_no",
        "payment_id",
        "invoice_id",
        "paying_system",
        "paid_cents",
        "journal",
    ),
    "receipt_history": (
        "round_no",
        "receipt_id",
        "source_round",
        "status",
        "reason",
        "destination",
        "recovered_via",
    ),
    "round_results": (
        "round_no",
        "record_system",
        "host",
        "receipt_route",
        "opening_cents",
        "paid_cents",
        "transferred_cents",
        "recognized_cents",
        "closing_cents",
        "invoice_count",
        "matched",
        "retry_minutes",
        "total_minutes",
        "overtime_cents",
        "waiting",
        "recovered",
        "ap_match",
        "ap_index",
        "internal_score",
        "firm_score",
    ),
    "events": (
        "event_id",
        "round_no",
        "event_type",
        "document_id",
        "invoice_id",
        "system",
        "actor",
        "quantity_milli",
        "amount_cents",
        "minutes",
        "outcome",
        "source_round",
    ),
}


WORKFORCE_COLUMNS = {
    **COLUMNS,
    "invoices": COLUMNS["invoices"]
    + ("received_cents", "verified_round", "remaining_minutes"),
    "round_results": COLUMNS["round_results"]
    + (
        "staffing_policy",
        "staff_cost_cents",
        "project_minutes",
        "processing_minutes",
        "backlog_count",
        "backlog_minutes",
        "completed_count",
        "received_cents",
        "accrual_opening_cents",
        "accrual_closing_cents",
        "late_count",
        "late_cents",
        "migration_action",
        "migration_source",
        "migration_target",
        "migration_fee_cents",
        "retention_cost_cents",
        "compared",
        "comparison_cents",
    ),
}


STOCK_COLUMNS = {
    **WORKFORCE_COLUMNS,
    "invoices": WORKFORCE_COLUMNS["invoices"] + ("warehouse_milli",),
    "stock": (
        "period",
        "opening_milli",
        "received_milli",
        "issued_milli",
        "recorded_milli",
        "counted",
        "variance_milli",
        "finished_open_milli",
        "produced_milli",
        "sold_milli",
        "finished_milli",
        "raw_cents",
        "finished_cents",
        "issued_cents",
        "cogs_cents",
        "short_milli",
        "flex_milli",
        "count_cost",
        "route",
        "received_cents",
    ),
}


SALES_COLUMNS = {**STOCK_COLUMNS, **customer_sales.COLUMNS}


PEOPLE_COLUMNS = {
    **SALES_COLUMNS,
    **work_analysis.COLUMNS,
    "work_summary": productivity.COLUMNS,
}


CONTROL_COLUMNS = {
    **PEOPLE_COLUMNS,
    "ap_controls": ("period", *invoice_controls.COLUMNS),
}


def project(
    records,
    team_key,
    *,
    workforce=None,
    stock=None,
    sales=None,
    people=None,
    control=None,
):
    """Return reconciled history or reject the entire inconsistent prefix."""
    if not isinstance(team_key, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", team_key):
        raise ValueError("Invalid team key")
    try:
        if people is None:
            people = bool(records and records[0]["payables"]["version"] == 7)
        if control is None:
            control = bool(records and "controls" in records[0]["payables"])
        if control and not people:
            raise ValueError("Invoice controls require productivity records")
        if sales is None:
            sales = people or bool(records and records[0]["payables"]["version"] == 6)
        if stock is None:
            stock = sales or bool(records and records[0]["payables"]["version"] == 5)
        if workforce is None:
            workforce = stock or bool(
                records and records[0]["payables"]["version"] == 4
            )
        if stock and not workforce:
            raise ValueError("Stock records require Finance history")
        if sales and not stock:
            raise ValueError("Sales records require physical inventory")
        if people and not sales:
            raise ValueError("Productivity requires sales records")
        tables = _project(records, team_key, workforce, stock, sales, people)
        if control:
            tables["ap_controls"] = []
        previous = 0.5
        for i, r in enumerate(records):
            p = r["payables"]
            if control != ("controls" in p):
                raise ValueError("Mixed invoice scoring profiles")
            if control:
                if not p["rows"] and p["rate"] is not None:
                    raise ValueError("Unexpected first-pass rate")
                metrics, _, _ = invoice_controls.measure(p, previous, records[:i])
                previous = metrics["score"]
                if (
                    metrics != p["controls"]
                    or previous != r["kpis"]["ap_match"]
                    or previous != r["kpi_indices"]["ap_match"]
                ):
                    raise ValueError("Unreconciled invoice controls")
                tables["ap_controls"].append(dict(period=p["period"], **metrics))
        if people:
            tables.update(work_analysis.history(records, team_key))
            tables["work_summary"] = productivity.summaries(records)
        if sales:
            tables.update(customer_sales.history(records, team_key))
        # Never emit a nested record from an unexpected change in an input field.
        for name, rows in tables.items():
            for row in rows:
                for field, cell in row.items():
                    if (name, field) in (
                        ("stock", "counted"),
                        ("sales_results", "connected"),
                    ):
                        continue
                    if cell is not None and type(cell) not in (str, int, float):
                        raise ValueError("Invalid company data cell")
                    if isinstance(cell, float) and not math.isfinite(cell):
                        raise ValueError("Invalid company measurement")
        return tables
    except (KeyError, TypeError, AttributeError, IndexError, ArithmeticError) as exc:
        raise ValueError("Malformed company history") from exc


def _document(key):
    # Escape existing underscores before replacing hyphens. This keeps the numeric
    # fixture keys unchanged while preventing a date parse by Nexus.
    return key.replace("_", "%5F").replace("-", "_")


def _event(
    t,
    kind,
    document,
    outcome,
    *,
    invoice=None,
    source=None,
    system=None,
    actor=None,
    qty=None,
    amount=None,
    minutes=None,
):
    return dict(
        event_id=f"{kind}_{periods.posting(t)}_{document}",
        round_no=t,
        event_type=kind,
        document_id=document,
        invoice_id=invoice,
        system=system,
        actor=actor,
        quantity_milli=qty,
        amount_cents=amount,
        minutes=minutes,
        outcome=outcome,
        source_round=t if source is None else source,
    )


def _project(records, team_key, workforce, stock, sales, people):
    movements = []
    physical = physical_stock.initial() if stock else None
    documents = {}
    queue = {}
    retry = 0
    version = 7 if people else 6 if sales else 5 if stock else 4 if workforce else 3
    destinations = (
        ("custom_erp", "kingdee", "erp", "sap", "netsuite") if workforce else ("custom_erp", "kingdee")
    )
    events = []
    owner = "erp"
    origin = {}
    invoices, payments, rounds, copies = [], [], [], []
    open_items = {}
    paid_ids = set()
    pending = {}
    for t, r in enumerate(records, periods.start(records)):
        p = r["payables"]
        c, d = p["credit"], p["delivery"]
        if (r["firm"], r["round"], p["period"], p["version"]) != (
            team_key,
            t,
            t,
            version,
        ):
            raise ValueError("Unexpected team, round or profile")
        if c["opening"] != sum(open_items.values()) or d["opening"] != len(pending):
            raise ValueError("Opening balance or queue mismatch")
        for x in c["payments"]:
            ref = x["invoice"]
            if (
                x["id"] in paid_ids
                or x["id"] != f"PAY-{periods.posting(t)}-{ref}"
                or x["owner"] != owner
                or x["posting"] != f"AP-{periods.posting(t)}"
                or x["currency"] != "USD"
                or type(x["amount"]) is not int
                or not 0 < x["amount"] <= open_items.get(ref, 0)
            ):
                raise ValueError("Invalid payment")
            paid_ids.add(x["id"])
            open_items[ref] -= x["amount"]
            events.append(
                _event(
                    t,
                    "payment",
                    _document(x["id"]),
                    "paid",
                    invoice=_document("INV-" + ref),
                    source=origin[ref],
                    system=owner,
                    amount=x["amount"],
                )
            )
            payments.append(
                dict(
                    round_no=t,
                    payment_id=_document(x["id"]),
                    invoice_id=_document("INV-" + ref),
                    paying_system=x["owner"],
                    paid_cents=x["amount"],
                    journal=_document(x["posting"]),
                )
            )
        m = c.get("transfer")
        if m is not None and (
            m["source"] != owner
            or m["target"] != c["owner"]
            or m["target"] not in destinations
            or m["target"] == owner
            or m["balance"] != c["opening"]
            or len(m["references"]) != len(set(m["references"]))
            or m["imported"] != sum(open_items.values())
            or set(m["references"]) != {k for k, v in open_items.items() if v}
        ):
            raise ValueError("Unreconciled transfer")
        if m is not None:
            owner = m["target"]
            for ref in m["references"]:
                key = _document("INV-" + ref)
                events.append(
                    _event(
                        t,
                        "transfer",
                        key,
                        "transferred",
                        invoice=key,
                        system=owner,
                        source=origin[ref],
                        amount=open_items[ref],
                    )
                )
        if owner != c["owner"]:
            raise ValueError("Register owner changed without transfer")
        if d["route"] == "native" and not erp_routes.stock_shared(
            r.get("implementations"), owner, d["host"]
        ):
            raise ValueError("Shared receipts require one inventory and payables ERP")
        if erp_routes.enabled(r.get("implementations")) and any(
            line["receipt_path"] not in ("paper", d["route"]) for line in p["rows"]
        ):
            raise ValueError("Receipt path differs from the selected delivery route")
        pattern = re.compile(re.escape(team_key) + f"-{periods.code(t)}-[0-9]{{3,}}")
        unfilled = set()
        for x in p["unfilled"]:
            ref = x["ref"]
            if ref in unfilled or not pattern.fullmatch(ref):
                raise ValueError("Invalid order reference")
            unfilled.add(ref)
            events.append(
                _event(t, "order", _document("PO-" + ref), "unfilled", qty=x["ordered"])
            )
        for x in p["rows"]:
            ref = x["ref"]
            if ref in origin or ref in unfilled or not pattern.fullmatch(ref):
                raise ValueError("Invalid invoice reference")
            if (
                type(x["accepted"]) is not int
                or x["accepted"] < 0
                or not 0 < x["received"] <= x["ordered"]
            ):
                raise ValueError("Invalid receipt")
            origin[ref] = t
            if not workforce:
                open_items[ref] = x["accepted"]
            key = _document("INV-" + ref)
            match_system = {"AI": "ai_invoice", "Finance": None, "ERP": owner}[
                x["actor"]
            ]
            outcome = (
                "matched"
                if x["first"]
                else ("reversed" if x["cleared"] else "reviewed")
            )
            events.extend(
                (
                    _event(
                        t,
                        "order",
                        _document("PO-" + ref),
                        "ordered",
                        invoice=key,
                        qty=x["ordered"],
                    ),
                    _event(
                        t,
                        "receipt",
                        _document("GR-" + ref),
                        x["receipt_path"],
                        invoice=key,
                        qty=x["received"],
                    ),
                )
            )
            if not workforce:
                events.extend(
                    (
                        _event(
                            t,
                            "invoice",
                            key,
                            "recognized",
                            invoice=key,
                            system=owner,
                            amount=x["accepted"],
                            qty=x["billed"],
                        ),
                        _event(
                            t,
                            "match",
                            key,
                            outcome,
                            invoice=key,
                            actor=x["actor"],
                            system=match_system,
                            minutes=x["minutes"],
                        ),
                    )
                )
            invoices.append(
                dict(
                    round_no=t,
                    invoice_id=key,
                    order_id=_document("PO-" + ref),
                    receipt_id=_document("GR-" + ref),
                    supplier=x["supplier"],
                    record_system=c["owner"],
                    actor=x["actor"],
                    receipt_path=x["receipt_path"],
                    interruption=x["interruption"] or "none",
                    first_pass=int(x["first"]),
                    staff_minutes=x["minutes"],
                    billed_cents=x["amount"],
                    recognized_cents=x["accepted"],
                    due_date=x.get("due"),
                )
            )
            if workforce:
                invoice = invoices[-1]
                invoice.update(
                    received_cents=x["accepted"],
                    verified_round=None,
                    remaining_minutes=x["minutes"],
                    recognized_cents=0,
                    staff_minutes=0,
                )
                documents[ref] = invoice
                queue[ref] = (x, match_system, outcome)
            if stock:
                invoices[-1]["warehouse_milli"] = x["warehouse_milli"]
            if x["receipt_path"] == "paper":
                pending[ref] = x["received"]
        if workforce:
            extra = _workforce(
                p, queue, documents, open_items, events, retry, r["balance_sheet"]
            )
            retry = p["workforce"]["retry_remaining"]
        seen = set()
        for status in ("pending", "recovered"):
            for x in d[status]:
                ref = x["ref"]
                if (
                    ref in seen
                    or ref not in pending
                    or origin[ref] != x["period"]
                    or pending[ref] != x["quantity"]
                    or x["target"] != owner
                ):
                    raise ValueError("Invalid receipt copy")
                seen.add(ref)
                if status == "recovered":
                    if origin[ref] >= t or x["via"] != d["route"]:
                        raise ValueError("Invalid recovery")
                    events.append(
                        _event(
                            t,
                            "recovery",
                            _document("GR-" + ref),
                            x["via"],
                            invoice=_document("INV-" + ref),
                            system=owner,
                            source=origin[ref],
                            qty=x["quantity"],
                        )
                    )
                copies.append(
                    dict(
                        round_no=t,
                        receipt_id=_document("GR-" + x["ref"]),
                        source_round=x["period"],
                        status=status,
                        reason=x["reason"],
                        destination=x["target"],
                        recovered_via=x.get("via"),
                    )
                )
        if seen != pending.keys():
            raise ValueError("Unreconciled receipt queue")
        for x in d["recovered"]:
            del pending[x["ref"]]
        if (
            c["closing"] != sum(open_items.values())
            or c["closing"]
            != round(r["balance_sheet"].get("trade_payable", 0) * 100_000_000)
            or (
                not workforce
                and sum(x["accepted"] for x in p["rows"]) != c["recognized"]
            )
            or sum(x["amount"] for x in c["payments"]) != p["settled"]
            or (
                not workforce
                and sum(x["minutes"] for x in p["rows"]) + d["retry_minutes"]
                != p["minutes"]
            )
            or sum(x["first"] for x in p["rows"]) != p["matched"]
            or (
                p["rows"]
                and p["matched"] / len(p["rows"])
                != (p["rate"] if "controls" in p else r["kpis"]["ap_match"])
            )
        ):
            raise ValueError("Closed figures differ from documents")
        if stock:
            physical = _stock(r, movements, physical, periods.start(records))
        rounds.append(
            dict(
                round_no=t,
                record_system=c["owner"],
                host=d["host"],
                receipt_route=d["route"],
                opening_cents=c["opening"],
                paid_cents=p["settled"],
                transferred_cents=m["imported"] if m else 0,
                recognized_cents=c["recognized"],
                closing_cents=c["closing"],
                invoice_count=len(p["rows"]),
                matched=p["matched"],
                retry_minutes=p["workforce"]["retry_minutes"]
                if workforce
                else d["retry_minutes"],
                total_minutes=p["minutes"],
                overtime_cents=p["overtime"],
                waiting=len(pending),
                recovered=len(d["recovered"]),
                ap_match=p["rate"] if "controls" in p else r["kpis"]["ap_match"],
                ap_index=r["kpi_indices"]["ap_match"],
                internal_score=r["perspectives"]["internal"],
                firm_score=r["firm_score"],
                **(extra if workforce else {}),
            )
        )
    return dict(
        invoices=invoices,
        payments=payments,
        receipt_history=copies,
        round_results=rounds,
        events=events,
        **({"stock": movements} if stock else {}),
    )


def _workforce(p, queue, documents, open_items, events, retry, balance_sheet):
    """Replay effort against the ordered queue before accepting recognition or ageing."""
    t, w, c = p["period"], p["workforce"], p["credit"]
    migration = p["migration"] or {}
    tasks = [
        dict(ref=ref, minutes=documents[ref]["remaining_minutes"]) for ref in queue
    ]
    expected = ap_capacity.allocate(
        w["policy"],
        migration.get("minutes", 0),
        retry + p["delivery"]["retry_minutes"],
        tasks,
    )
    if (
        any(w[k] != value for k, value in expected.items())
        or w["used"] != p["minutes"]
        or w["overtime_cents"] != p["overtime"]
        or w["completed_count"] != len(w["completed"])
        or w["backlog_count"] != len(w["remaining"])
        or w["completed"] != c["recognized_refs"]
    ):
        raise ValueError("Unreconciled Finance work")
    received = sum(x["accepted"] for x in p["rows"])
    opening = sum(documents[ref]["received_cents"] for ref in queue) - received
    remaining = {x["ref"]: x["minutes"] for x in w["remaining"]}
    for row in p["rows"]:
        if row["verified"] is not (row["ref"] not in remaining) or row[
            "due"
        ] != invoice_register.day(t + 2):
            raise ValueError("Invalid invoice verification or terms")
    transfer = c.get("transfer")
    action = migration.get("action")
    if bool(transfer) != (action in ("switch", "rollback")):
        raise ValueError("Migration and transfer disagree")
    if migration:
        action = action or ("standby" if migration["retention_cost"] else "parallel")
        compare = action == "parallel"
        if (
            action
            not in ("parallel", "standby", "switch", "rollback", "retire", "cancel")
            or migration["source"] != (transfer["source"] if transfer else c["owner"])
            or migration["target"] not in invoice_register.FIELDS
            or migration["target"] == migration["source"]
            or (
                transfer
                and (
                    migration["target"] != transfer["target"]
                    or migration["fee"] != transfer["fee"]
                )
            )
            or migration["compared"] != (c["open_count"] if compare else 0)
            or migration["comparison_cents"] != (c["closing"] if compare else 0)
        ):
            raise ValueError("Unreconciled migration or comparison")
        events.append(
            _event(
                t,
                "migration",
                f"AP_{periods.posting(t)}",
                action,
                system=migration["target"],
                minutes=w["project_minutes"],
                amount=migration["fee"] + migration["retention_cost"],
            )
        )
    recognized = 0
    for ref, (row, system, outcome) in list(queue.items()):
        invoice = documents[ref]
        key = invoice["invoice_id"]
        source = invoice["round_no"]
        minutes = invoice["remaining_minutes"] - remaining.get(ref, 0)
        invoice["staff_minutes"] += minutes
        invoice["remaining_minutes"] -= minutes
        if minutes:
            events.append(
                _event(
                    t,
                    "match",
                    key,
                    "in progress" if ref in remaining else outcome,
                    invoice=key,
                    source=source,
                    actor=row["actor"],
                    system=system,
                    minutes=minutes,
                )
            )
        if ref in remaining:
            continue
        value = row["accepted"]
        recognized += value
        open_items[ref] = value
        del queue[ref]
        invoice.update(
            verified_round=t, recognized_cents=value, record_system=c["owner"]
        )
        events.append(
            _event(
                t,
                "invoice",
                key,
                "recognized",
                invoice=key,
                source=source,
                system=c["owner"],
                amount=value,
                qty=row["billed"],
            )
        )
    accrual = sum(documents[ref]["received_cents"] for ref in queue)
    late = []
    for ref, doc in documents.items():
        age = t - doc["round_no"]
        if age:
            value = doc["received_cents"]
            unpaid = open_items.get(ref, value)
            late.append(max(0, unpaid - (value - value // 2 if age == 1 else 0)))
    if (
        opening != c["accrual_opening"]
        or received != c["received_cents"]
        or recognized != c["recognized"]
        or accrual != c["accrual_closing"]
        or accrual
        != round(balance_sheet.get("receipt_accrual", 0) * invoice_register.SCALE)
        or sum(late) != c["late_cents"]
        or sum(value > 0 for value in late) != c["late_count"]
        or sum(value > 0 for value in open_items.values()) != c["open_count"]
    ):
        raise ValueError("Unreconciled accrual, verification or overdue amount")
    return dict(
        staffing_policy=w["policy"],
        staff_cost_cents=w["staff_cost"],
        project_minutes=w["project_minutes"],
        processing_minutes=w["processing_minutes"],
        backlog_count=w["backlog_count"],
        backlog_minutes=w["backlog_minutes"],
        completed_count=w["completed_count"],
        received_cents=received,
        accrual_opening_cents=opening,
        accrual_closing_cents=accrual,
        late_count=c["late_count"],
        late_cents=c["late_cents"],
        migration_action=action,
        migration_source=migration.get("source"),
        migration_target=migration.get("target"),
        migration_fee_cents=migration.get("fee", 0),
        retention_cost_cents=migration.get("retention_cost", 0),
        compared=migration.get("compared", 0),
        comparison_cents=migration.get("comparison_cents", 0),
    )


def _stock(record, movements, opening, first=1):
    """Replay the warehouse ledger. Only the named student fields leave this function."""
    p = record["payables"]
    stock = {key: p["stock"][key] for key in STOCK_COLUMNS["stock"]}
    for key, value in stock.items():
        if key in ("counted", "route") or (key == "variance_milli" and value is None):
            continue
        if type(value) is not int:
            raise ValueError("Invalid inventory measurement")
    rows = p["rows"]
    if any(
        type(row["warehouse_milli"]) is not int
        or type(row["received"]) is not int
        or not row["received"] <= row["warehouse_milli"] <= row["ordered"]
        or (
            row["receipt_path"] in ("integration", "native")
            and row["warehouse_milli"] != row["received"]
        )
        for row in rows
    ):
        raise ValueError("Invalid warehouse receipt")
    route = "connected" if p["delivery"]["route"] in ("integration", "native") else "manual"
    if (
        stock["period"] != p["period"]
        or stock["opening_milli"] != opening["recorded_milli"]
        or stock["finished_open_milli"] != opening["finished_milli"]
        or stock["produced_milli"] != round(record["ops"]["production"] * 1000)
        or stock["sold_milli"] != round(record["ops"]["sold"] * 1000)
        or stock["route"] != route
        or stock["received_milli"] != sum(row["warehouse_milli"] for row in rows)
        or stock["received_cents"] != p["credit"]["received_cents"]
        or stock["count_cost"] != (purchasing.COUNT_COST if stock["counted"] else 0)
        or stock["flex_milli"]
        != sum(row["received"] for row in rows if row["supplier"] == "flex")
        or stock["short_milli"] < 0
    ):
        raise ValueError("Inventory opening, receipt or count mismatch")
    closing, variance, issued, cogs = physical_stock.move(
        opening,
        first=first,
        period=p["period"],
        received_milli=sum(row["received"] for row in rows),
        recorded_receipts_milli=stock["received_milli"],
        received_cents=stock["received_cents"],
        issued_milli=stock["issued_milli"],
        produced_milli=stock["produced_milli"],
        sold_milli=stock["sold_milli"],
        counted=stock["counted"],
    )
    if (
        stock["variance_milli"] != variance
        or stock["issued_cents"] != issued
        or stock["cogs_cents"] != cogs
        or any(
            stock[k] != closing[k]
            for k in ("recorded_milli", "finished_milli", "raw_cents", "finished_cents")
        )
        or closing["raw_cents"] + closing["finished_cents"]
        != round(record["balance_sheet"]["inventory"] * invoice_register.SCALE)
        or cogs
        != round(record["income_statement"]["materials_cogs"] * invoice_register.SCALE)
    ):
        raise ValueError("Inventory movement or valuation does not reconcile")
    movements.append(stock)
    return closing
