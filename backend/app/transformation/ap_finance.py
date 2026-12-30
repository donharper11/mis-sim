"""Quarter close for capacity-limited AP. Monetary document values are USD cents."""

from . import invoice_register as ap
from . import periods


def _late(row, t):
    """Unpaid principal scheduled through t, including unverified receipts."""
    age = t - row["period"]
    if age < 1:
        return 0
    due = row["accepted"] // 2 if age == 1 else row["accepted"]
    return max(0, due - sum(p["amount"] for p in row.get("payments", [])))


def _post(ledger, t, received, recognized, paid, staff_cost):
    for amount, description, debit, credit, flow, category in (
        (
            received,
            "Material receipts",
            "inventory",
            "receipt_accrual",
            "noncash",
            "production",
        ),
        (
            recognized,
            "Verified supplier invoices",
            "receipt_accrual",
            "trade_payable",
            "noncash",
            "ap_recognition",
        ),
        (
            paid,
            f"Supplier payments AP-{periods.posting(t)}",
            "trade_payable",
            "cash",
            "operating",
            "ap_payment",
        ),
        (
            staff_cost,
            "Accounts payable staff",
            "unit_run_cost",
            "cash",
            "operating",
            "ap_staff",
        ),
    ):
        ledger.post(
            t,
            description,
            [(debit, amount / ap.SCALE), (credit, -amount / ap.SCALE)],
            flow,
            category,
        )


def close(firm, report, event, work):
    """Accrue all receipts now. Only completed reviews become payable next cycle."""
    t = report["period"]
    book = firm.register
    pending = book["unverified"]
    opening = sum(r["accepted"] for r in pending)
    ledger = firm.ledger
    if (
        book["period"] != t - 1
        or round(-ledger.balance("receipt_accrual") * ap.SCALE) != opening
        or round(-ledger.balance("trade_payable") * ap.SCALE) != event["opening"]
    ):
        raise ValueError("Opening AP balances or period do not reconcile")

    fields = ("ref", "supplier", "ordered", "received", "accepted", "minutes")
    new = [dict(period=t, **{k: r[k] for k in fields}) for r in report["rows"]]
    received = sum(r["accepted"] for r in new)
    jobs = pending + new
    refs = [r["ref"] for r in jobs]
    completed = list(work["completed"])
    remaining = work["remaining"]
    if (
        refs != completed + [r["ref"] for r in remaining]
        or len(set(refs)) != len(refs)
        or set(refs).intersection(r["ref"] for r in book["items"])
    ):
        raise ValueError("AP work must partition the receipt queue in FIFO order")
    if received != report["settled"] or any(
        type(r["accepted"]) is not int or r["accepted"] < 0 for r in jobs
    ):
        raise ValueError("Receipt values differ from production materials")

    queue = []
    for job, left in zip(jobs[len(completed) :], remaining, strict=True):
        minutes = left["minutes"]
        if type(minutes) is not int or not 0 < minutes <= job["minutes"]:
            raise ValueError("Invalid remaining AP minutes")
        queue.append(dict(job, minutes=minutes))

    # A delayed verification keeps the original issue date and payment terms.
    verified = {
        r["ref"]: ap.recognize(book, r, r["period"])
        for r in jobs[: len(completed)]
        if r["accepted"]
    }
    recognized = sum(r["accepted"] for r in verified.values())
    accrual = sum(r["accepted"] for r in queue)
    paid = sum(p["amount"] for p in event["payments"])
    items = book["items"] + list(verified.values())
    suppliers = ap.reconcile(dict(book, items=items))
    closing = sum(s["balance"] for s in suppliers.values())
    if (
        opening + received - recognized != accrual
        or event["opening"] + recognized - paid != closing
    ):
        raise ValueError("Receipt and invoice movements do not reconcile")

    _post(ledger, t, received, recognized, paid, work["staff_cost"])
    if (
        round(-ledger.balance("trade_payable") * ap.SCALE) != closing
        or round(-ledger.balance("receipt_accrual") * ap.SCALE) != accrual
    ):
        raise ValueError("Supplier accounts differ from register")

    book.update(period=t, items=items, unverified=queue)
    late = [_late(r, t) for r in items + queue]
    done = set(completed)
    for r in report["rows"]:
        ref = r["ref"]
        r.update(due=ap.day(t + 2), verified=ref in done)
        if ref in verified:
            r["local"] = verified[ref]["local"]
    report.update(
        version=4,
        settled=paid,
        credit=dict(
            **event,
            recognized=recognized,
            closing=closing,
            suppliers=suppliers,
            open_count=len(items),
            accrual_opening=opening,
            accrual_closing=accrual,
            received_cents=received,
            recognized_refs=completed,
            late_count=sum(amount > 0 for amount in late),
            late_cents=sum(late),
        ),
    )
