"""Quarter-close evidence derived from the v7 document stream, without changing it."""

from datetime import date, timedelta

from . import periods
from .invoice_register import day


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _quantity(value):
    _check(type(value) is int and value >= 0, "Invalid document quantity")
    return value


def _result(n, d, previous, status, details, missed=False):
    if d:
        value = n / d
    elif missed:
        value = 0.0
        status = "No shipments eligible and orders past promise without dispatch. Zero credit."
    else:
        value = previous
        status += f" No exposure. Retain prior or opening rate ({value:.2%})."
    return dict(
        value=value,
        numerator=n / 1000,
        denominator=d / 1000,
        status=status,
        details=details,
    )


def _stock(p, physical, book, previous):
    stock = p["stock"]
    _check(
        len({r["ref"] for r in p["rows"]}) == len(p["rows"]), "Duplicate signed receipt"
    )
    signed = sum(_quantity(row["received"]) for row in p["rows"])
    copied = sum(_quantity(row["warehouse_milli"]) for row in p["rows"])
    issued = _quantity(stock["issued_milli"])
    _check(
        stock["opening_milli"] == book and stock["received_milli"] == copied,
        "Incorrect warehouse opening or receipts",
    )
    exposure = max(book + copied, physical + signed)
    actual = _quantity(physical + signed - issued)
    recorded = _quantity(book + copied - issued)
    correction = actual - recorded if stock["counted"] else None
    _check(
        stock["variance_milli"] == correction
        and stock["recorded_milli"] == recorded + (correction or 0),
        "Incorrect inventory correction",
    )
    error = abs(actual - recorded)
    result = _result(
        exposure - error,
        exposure,
        previous,
        "Independent reconciliation before any count correction. Quantities in units.",
        [
            {
                "Opening record": book / 1000,
                "Signed opening": physical / 1000,
                "Recorded receipts": copied / 1000,
                "Signed receipts": signed / 1000,
                "Issued": issued / 1000,
                "Before count": recorded / 1000,
                "Reconstructed balance": actual / 1000,
                "Absolute difference": error / 1000,
                "Exposure": exposure / 1000,
                "Count correction": None if correction is None else correction / 1000,
            }
        ],
    )
    return actual, stock["recorded_milli"], result


def _orders(sales, opening, t, start, stop, delay=0):
    """Date the opening order schedule once. Backlogs keep their original promises."""
    rows = sales["rows"]
    _check(type(sales["connected"]) is bool, "Missing warehouse route")
    _check(
        sum(x[0] for x in opening.values()) == sales["opening_milli"],
        "Incorrect opening order book",
    )
    _check(
        sum(r["ordered_milli"] for r in rows if r["origin"] == t)
        == sales["ordered_milli"],
        "Incorrect new demand",
    )
    fresh = sum(row["origin"] == t for row in rows)
    position = 0
    carry = {}
    seen = set()
    shipments = []
    # Spread this quarter's new order book over available intake days.
    days = (stop - start).days - 4
    for row in rows:
        key = row["order_id"]
        _check(key not in seen, "Duplicate customer order")
        seen.add(key)
        qty = _quantity(row["ordered_milli"])
        sent = _quantity(row["shipped_milli"])
        waiting = _quantity(row["open_milli"])
        cancelled = _quantity(row["cancelled_milli"])
        _check(qty and qty == sent + waiting + cancelled, "Unbalanced customer order")
        if row["origin"] == t:
            accepted = start + timedelta(days=(2 * position + 1) * days // (2 * fresh))
            position += 1
            _check(not cancelled and key not in opening, "Premature order cancellation")
        else:
            old = opening.pop(key, None)
            _check(
                old
                and old[0] == qty
                and old[2] == row["segment"]
                and row["origin"] == t - 1
                and not waiting,
                "Invalid carried order",
            )
            accepted = old[1]
        if waiting:
            carry[key] = waiting, accepted, row["segment"]
        shipment = row["shipment_id"]
        _check(
            shipment == (f"SH-{key}-{periods.code(t)}" if sent else None),
            "Invalid shipment identity",
        )
        promised = accepted + timedelta(days=14)
        dispatched = arrival = None
        if sent:
            dispatched = max(accepted, start) + timedelta(
                days=(2 if sales["connected"] else 4) + delay
            )
            # A stable 4–13 day transport lane, identical for firms serving the same customer lot.
            lane = (
                sum(ord(c) for c in row["segment"])
                + 7 * int(key.rsplit("-", 1)[-1])
                + 3 * t
            )
            saved = int((lane * 37) % 100 < sales.get("routing", 0) * 100)
            # Paid priority carriage shortens the transport leg, never the promise date.
            express = 2 if key in sales.get("priority_orders", ()) else 0
            arrival = dispatched + timedelta(days=4 + lane % 10 - saved - express)
        shipments.append((row, accepted, promised, dispatched, arrival))
    for field in ("open_milli", "cancelled_milli"):
        _check(
            sum(r[field] for r in rows) == sales[field],
            "Incorrect customer order roll-forward",
        )
    _check(
        not opening and sum(r["shipped_milli"] for r in rows) == sales["shipped_milli"],
        "Missing order or shipment",
    )
    return carry, shipments


def _delivery(sales, opening, pending, t, previous, delay=0):
    start, stop = date.fromisoformat(day(t)), date.fromisoformat(day(t + 1))
    carry, current = _orders(sales, opening, t, start, stop, delay)
    details = []
    later = []
    n = d = 0
    missed = False
    for row, accepted, promised, dispatched, arrival in pending + current:
        sent = row["shipped_milli"]
        # Evaluate each dispatch exactly once, when both release and promise have occurred.
        eligible = sent if sent and start <= max(dispatched, promised) < stop else 0
        timely = eligible if eligible and arrival <= promised else 0
        n += timely
        d += eligible
        if sent and (arrival >= stop or promised >= stop):
            later.append((row, accepted, promised, dispatched, arrival))
        active = dispatched is None or dispatched >= start
        waiting = row["open_milli"] if active else 0
        cancelled = row["cancelled_milli"] if active else 0
        if promised < stop and (waiting or cancelled):
            missed = True
        arrived = arrival is not None and arrival < stop
        details.append(
            {
                "Order": row["order_id"],
                "Shipment": row["shipment_id"],
                "Ordered": accepted.isoformat(),
                "Promised": promised.isoformat(),
                "Dispatched": dispatched.isoformat() if dispatched else None,
                "Arrived": arrival.isoformat() if arrived else None,
                "Shipped units": sent / 1000,
                "Open units": waiting / 1000,
                "Cancelled units": cancelled / 1000,
                "Eligible units": eligible / 1000,
                "On-time units": timely / 1000,
                "Status": ("Cancelled" if cancelled else "Outstanding")
                if not sent
                else ("On time" if timely else "Late")
                if eligible
                else "Promise pending"
                if promised >= stop
                else "Late arrival already scored",
            }
        )
    result = _result(
        n,
        d,
        previous,
        "Shipped units assessed once when both dispatch and promise dates have passed. Unshipped demand affects fill.",
        details,
        missed,
    )
    return carry, later, result


def observe(history, payables, t):
    """Replay the closed prefix in order. No private stock field or later close is consulted."""
    _check(
        type(t) is int and len(history) == t - periods.start(history, t),
        "Incomplete observation history",
    )
    from .department_work import delay

    physical = book = 0
    stock = {"value": 0.985}
    delivery = {"value": 0.82}
    carry, pending = {}, []
    for period, p in enumerate(
        [r["payables"] for r in history] + [payables], periods.start(history, t)
    ):
        _check(
            p["version"] == 7
            and p["period"] == period
            and p["stock"]["period"] == period,
            "Incorrect observation period",
        )
        physical, book, stock = _stock(p, physical, book, stock["value"])
        index = period - periods.start(history, t)
        previous = (
            history[index - 1].get("administration", {}).get("department_work", {})
            if index
            else {}
        )
        carry, pending, delivery = _delivery(
            p["sales"], carry, pending, period, delivery["value"], delay(previous) - p.get("advance_days", 0)
        )
    return dict(inventory_accuracy=stock, on_time=delivery)
