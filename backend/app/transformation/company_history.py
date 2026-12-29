"""Student-visible closed company records, derived without changing simulation state.

The caller selects one run and its closed prefix. This layer checks team identity,
document references, period order and controls, then copies only named fields.
Amounts are cents, quantities thousandths. Event amounts have different meanings
by type (invoice recognition, payment, or balance moved). Never sum across types.
"""

import math
import re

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


def project(records, team_key):
    """Return reconciled history or reject the entire inconsistent prefix."""
    if not isinstance(team_key, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", team_key):
        raise ValueError("Invalid team key")
    try:
        tables = _project(records, team_key)
        # Never emit a nested record from an unexpected change in an input field.
        for rows in tables.values():
            for row in rows:
                for cell in row.values():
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
        event_id=f"{kind}_{t}_{document}",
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


def _project(records, team_key):
    events = []
    owner = "erp"
    origin = {}
    invoices, payments, rounds, copies = [], [], [], []
    open_items = {}
    paid_ids = set()
    pending = {}
    for t, r in enumerate(records, 1):
        p = r["payables"]
        c, d = p["credit"], p["delivery"]
        if (r["firm"], r["round"], p["period"], p["version"]) != (team_key, t, t, 3):
            raise ValueError("Unexpected team, round or profile")
        if c["opening"] != sum(open_items.values()) or d["opening"] != len(pending):
            raise ValueError("Opening balance or queue mismatch")
        for x in c["payments"]:
            ref = x["invoice"]
            if (
                x["id"] in paid_ids
                or x["id"] != f"PAY-{t}-{ref}"
                or x["owner"] != owner
                or x["posting"] != f"AP-{t}"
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
            or m["target"] not in ("custom_erp", "kingdee")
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
        pattern = re.compile(re.escape(team_key) + f"-{t:02}-[0-9]{{3,}}")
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
            if ref in open_items or ref in unfilled or not pattern.fullmatch(ref):
                raise ValueError("Invalid invoice reference")
            if (
                type(x["accepted"]) is not int
                or x["accepted"] < 0
                or not 0 < x["received"] <= x["ordered"]
            ):
                raise ValueError("Invalid receipt")
            origin[ref] = t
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
            if x["receipt_path"] == "paper":
                pending[ref] = x["received"]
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
            or sum(x["accepted"] for x in p["rows"]) != c["recognized"]
            or sum(x["amount"] for x in c["payments"]) != p["settled"]
            or sum(x["minutes"] for x in p["rows"]) + d["retry_minutes"] != p["minutes"]
            or sum(x["first"] for x in p["rows"]) != p["matched"]
            or (p["rows"] and p["matched"] / len(p["rows"]) != r["kpis"]["ap_match"])
        ):
            raise ValueError("Closed figures differ from documents")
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
                retry_minutes=d["retry_minutes"],
                total_minutes=p["minutes"],
                overtime_cents=p["overtime"],
                waiting=len(pending),
                recovered=len(d["recovered"]),
                ap_match=r["kpis"]["ap_match"],
                ap_index=r["kpi_indices"]["ap_match"],
                internal_score=r["perspectives"]["internal"],
                firm_score=r["firm_score"],
            )
        )
    return dict(
        invoices=invoices,
        payments=payments,
        receipt_history=copies,
        round_results=rounds,
        events=events,
    )
