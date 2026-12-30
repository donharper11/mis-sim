"""Customer credit sales and cash receipts. Money is USD cents, quantities milliunits."""

from . import fulfillment
from .invoice_register import SCALE

FOLLOWUP_FEE = 250_000
_INVOICE_FIELDS = {
    "invoice_id",
    "shipment_id",
    "order_id",
    "customer",
    "segment",
    "origin",
    "period",
    "due_period",
    "gross_cents",
    "credit_cents",
    "net_cents",
}


def _amount(value):
    return type(value) is int and value >= 0


def _validate_invoice(doc):
    if (
        not isinstance(doc, dict)
        or doc.keys() != _INVOICE_FIELDS
        or not isinstance(doc["shipment_id"], str)
        or doc["invoice_id"] != "AR-" + doc["shipment_id"]
        or type(doc["period"]) is not int
        or type(doc["due_period"]) is not int
        or doc["due_period"] != doc["period"] + 1
        or not all(
            _amount(doc[key]) for key in ("gross_cents", "credit_cents", "net_cents")
        )
        or doc["gross_cents"] - doc["credit_cents"] != doc["net_cents"]
    ):
        raise ValueError("Invalid customer invoice")


def _invoice(row, period):
    shipped, returned, price = (
        row["shipped_milli"],
        row["returned_milli"],
        row["price_cents"],
    )
    if (
        not all(_amount(v) for v in (shipped, returned, price))
        or not price
        or returned > shipped
    ):
        raise ValueError("Invalid shipment or return")
    if not shipped:
        return None
    # Round both documents half up to a cent. Full returns always cancel the invoice.
    gross = (price * shipped + 500) // 1000
    credit = (price * returned + 500) // 1000
    return dict(
        invoice_id="AR-" + row["shipment_id"],
        shipment_id=row["shipment_id"],
        order_id=row["order_id"],
        customer=row["customer"],
        segment=row["segment"],
        origin=row["origin"],
        period=period,
        due_period=period + 1,
        gross_cents=gross,
        credit_cents=credit,
        net_cents=gross - credit,
    )


def settle(firm, period, rows, items, policy, first=1, value=None):
    """Collect only prior sales. Every fourth customer in a segment normally pays one quarter late."""
    if (
        policy not in ("standard", "followup")
        or type(period) is not int
        or period < first
    ):
        raise ValueError("Invalid collection policy or period")
    invoices, collections, remaining = [], [], []
    seen = set()
    eligible = 0
    reminded = []
    for item in items:
        _validate_invoice(item)
        lot = fulfillment.verify_ids(firm, item["period"], item, first)
        if item["invoice_id"] in seen:
            raise ValueError("Duplicate opening invoice")
        seen.add(item["invoice_id"])
        age = period - item["period"]
        if not item["net_cents"] or age not in (1, 2) or (age == 2 and lot % 4):
            raise ValueError("Invalid opening customer balance")
        deferred = policy == "standard" and age == 1 and lot % 4 == 0
        if deferred:
            eligible += 1
        prompt = (
            deferred
            and value is not None
            and round(eligible * value["reminders"])
            > round((eligible - 1) * value["reminders"])
        )
        if deferred and not prompt:
            remaining.append(dict(item))
        else:
            if deferred:
                reminded.append(item["invoice_id"])
            collections.append(
                dict(
                    collection_id="RC-" + item["invoice_id"],
                    invoice_id=item["invoice_id"],
                    customer=item["customer"],
                    period=period,
                    amount_cents=item["net_cents"],
                )
            )
    for row in rows:
        fulfillment.verify_ids(firm, period, row, first)
        doc = _invoice(row, period)
        if doc is None:
            continue
        if doc["invoice_id"] in seen:
            raise ValueError("Duplicate shipment invoice")
        seen.add(doc["invoice_id"])
        invoices.append(doc)
        if doc["net_cents"]:
            remaining.append(dict(doc))

    result = dict(
        items=remaining,
        **({"reminded": reminded} if value is not None else {}),
        invoices=invoices,
        collections=collections,
        opening_cents=sum(x["net_cents"] for x in items),
        gross_cents=sum(x["gross_cents"] for x in invoices),
        credit_cents=sum(x["credit_cents"] for x in invoices),
        revenue_cents=sum(x["net_cents"] for x in invoices),
        collected_cents=sum(x["amount_cents"] for x in collections),
        closing_cents=sum(x["net_cents"] for x in remaining),
        overdue_cents=sum(
            x["net_cents"] for x in remaining if x["due_period"] <= period
        ),
        fee_cents=FOLLOWUP_FEE if items and policy == "followup" else 0,
    )
    _reconcile(period, result)
    return result


def _reconcile(period, result):
    """Check document identities and subledger totals before posting any cash."""
    invoices, items, collections = (
        result["invoices"],
        result["items"],
        result["collections"],
    )
    for rows in (invoices, items, collections):
        if len({x["invoice_id"] for x in rows}) != len(rows):
            raise ValueError("Duplicate invoice or collection")
    for doc in invoices + items:
        _validate_invoice(doc)
    opening = result["opening_cents"]
    gross = sum(x["gross_cents"] for x in invoices)
    credit = sum(x["credit_cents"] for x in invoices)
    collected = sum(x["amount_cents"] for x in collections)
    closing = sum(x["net_cents"] for x in items)
    overdue = sum(x["net_cents"] for x in items if x["due_period"] <= period)
    new_ids = {x["invoice_id"] for x in invoices}
    current = {x["invoice_id"]: x for x in invoices if x["net_cents"]}
    outstanding = {x["invoice_id"]: x for x in items}
    if (
        any(x["period"] != period for x in invoices)
        or any(
            x["period"] not in (period - 1, period) or not x["net_cents"] for x in items
        )
        or current != {k: x for k, x in outstanding.items() if x["period"] == period}
        or any(
            x["collection_id"] != "RC-" + x["invoice_id"]
            or x["period"] != period
            or x["invoice_id"] in outstanding
            or x["invoice_id"] in new_ids
            or not _amount(x["amount_cents"])
            or not x["amount_cents"]
            for x in collections
        )
        or not _amount(opening)
        or result["fee_cents"] not in (0, FOLLOWUP_FEE)
        or (result["fee_cents"] and (not opening or overdue))
        or result["gross_cents"] != gross
        or result["credit_cents"] != credit
        or result["revenue_cents"] != gross - credit
        or result["collected_cents"] != collected
        or result["closing_cents"] != closing
        or result["overdue_cents"] != overdue
        or opening + gross - credit - collected != closing
    ):
        raise ValueError("Customer balances do not reconcile")


def post(ledger, period, result):
    """Post credit revenue, cash collections and any collection labor once per close."""
    _reconcile(period, result)
    if any(
        entry["category"] in ("ar_invoice", "ar_collection", "ar_followup")
        or any(
            account in ("trade_receivable", "revenue") for account, _ in entry["lines"]
        )
        for entry in ledger.round_entries(period)
    ):
        raise ValueError("Duplicate sales or cash posting")
    if round(ledger.balance("trade_receivable") * SCALE) != result["opening_cents"]:
        raise ValueError("Opening receivables differ from ledger")
    revenue = result["revenue_cents"] / SCALE
    cash = result["collected_cents"] / SCALE
    fee = result["fee_cents"] / SCALE
    ledger.post(
        period,
        "Credit sales net of returns",
        [("trade_receivable", revenue), ("revenue", -revenue)],
        "noncash",
        "ar_invoice",
    )
    ledger.post(
        period,
        "Customer payments",
        [("cash", cash), ("trade_receivable", -cash)],
        "operating",
        "ar_collection",
    )
    ledger.post(
        period,
        "Collection follow-up",
        [("unit_run_cost", fee), ("cash", -fee)],
        "operating",
        "ar_followup",
    )
    if round(ledger.balance("trade_receivable") * SCALE) != result["closing_cents"]:
        raise ValueError("Closing receivables differ from ledger")
    # Keep a cleared subledger empty after floating-point journal arithmetic.
    if not result["closing_cents"]:
        ledger.balances["trade_receivable"] = 0.0
