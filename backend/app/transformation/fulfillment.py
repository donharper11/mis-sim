"""Quarterly customer orders, stock reservations, dispatch and damaged returns.

The stock ledger issues all shipped units. Damaged returns receive a credit
but are not resalable. A new order can wait one quarter at its original price.
"""

import re
from fractions import Fraction

from . import periods

LOT_MILLI = 10_000
MANUAL_LIMIT = 380_000
CONNECTED_LIMIT = 520_000
_BACKLOG_FIELDS = {
    "order_id",
    "customer",
    "segment",
    "origin",
    "price_cents",
    "open_milli",
}


def _token(key):
    if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9_-]+", key):
        raise ValueError("Invalid team or segment key")
    return key.replace("-", "%2D")


def _integer(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError("Invalid fulfillment quantity, period or price")


def _order(firm, origin, segment, lot, price, quantity):
    key = f"{_token(segment)}-{lot:03}"
    return dict(
        order_id=f"SO-{firm}-{periods.code(origin)}-{key}",
        customer=f"C-{firm}-{key}",
        segment=segment,
        origin=origin,
        price_cents=price,
        open_milli=quantity,
    )


def check_open_orders(backlog, previous_rows, price_cents, agreements=None):
    """A resumed order keeps the original quote, remaining quantity and FIFO position."""
    expected = [
        {k: row[k] for k in _BACKLOG_FIELDS}
        for row in previous_rows
        if row["open_milli"]
    ]
    locked = {
        a["customer"]: a["price_cents"]
        for group in (agreements or {}).values()
        for a in group
        if a["status"] == "Renewed"
    }
    if backlog != expected or any(
        row["price_cents"] != locked.get(row["customer"], price_cents[row["segment"]])
        for row in backlog
    ):
        raise ValueError("Outstanding orders differ from original customer terms")


def _validate_backlog(firm, period, backlog, first):
    if not isinstance(backlog, list):
        raise ValueError("Expected a backlog list")
    last_lot = {}
    for order in backlog:
        if not isinstance(order, dict) or order.keys() != _BACKLOG_FIELDS:
            raise ValueError("Invalid backlog fields")
        _integer(order["origin"], first)
        _integer(order["price_cents"], 1)
        _integer(order["open_milli"], 1)
        if order["origin"] != period - 1 or order["open_milli"] > LOT_MILLI:
            raise ValueError("Stale or oversized backlog order")
        segment = order["segment"]
        lot = _verify_order(firm, order)
        if lot <= last_lot.get(segment, 0):
            raise ValueError("Duplicate or misordered backlog document")
        last_lot[segment] = lot


def _verify_order(firm, order):
    ref = order.get("order_id")
    if not isinstance(ref, str) or not re.fullmatch(
        r"[0-9]{3,}", ref.rsplit("-", 1)[-1]
    ):
        raise ValueError("Invalid order ID")
    lot = int(ref.rsplit("-", 1)[-1])
    _integer(lot, 1)
    expected = _order(firm, order["origin"], order.get("segment"), lot, 0, 0)
    if ref != expected["order_id"] or order.get("customer") != expected["customer"]:
        raise ValueError("Foreign or inconsistent customer order")
    return lot


def _shipment(order_id, period):
    return f"SH-{order_id}-{periods.code(period)}"


def verify_ids(firm, period, row, first=1):
    """Verify a shipment or saved invoice and return its customer lot number."""
    _integer(period, first)
    if not isinstance(row, dict) or "shipment_id" not in row:
        raise ValueError("Incomplete fulfillment row")
    _integer(row.get("origin"), first)
    if row["origin"] not in (period - 1, period):
        raise ValueError("Invalid customer order period")
    lot = _verify_order(_token(firm), row)
    expected = _shipment(row["order_id"], period)
    if "shipped_milli" in row:
        _integer(row["shipped_milli"])
        if not row["shipped_milli"]:
            expected = None
    elif row.get("invoice_id") != "AR-" + expected:
        raise ValueError("Invalid invoice reference")
    if row["shipment_id"] != expected:
        raise ValueError("Invalid shipment reference")
    return lot


def _new_orders(firm, period, demand, price, agreements=None):
    # Spread each segment's arrivals evenly across the quarter. A stable tie
    # break prevents dictionary insertion order deciding who gets scarce stock.
    queue = []
    for segment, qty in demand.items():
        _token(segment)
        _integer(qty)
        returns = sorted(
            (
                a
                for a in (agreements or {}).get(segment, [])
                if a["status"] == "Renewed"
            ),
            key=lambda a: a["lot"],
        )
        for a in returns:
            qty -= a["quantity_milli"]
            order = _order(
                firm, period, segment, a["lot"], a["price_cents"], a["quantity_milli"]
            )
            if (
                a["customer"] != order["customer"]
                or not 0 < a["quantity_milli"] <= LOT_MILLI
            ):
                raise ValueError("Agreement identity or quantity mismatch")
            queue.append((Fraction(0), segment, order))
        if qty < 0:
            raise ValueError("Reserved sales exceed segment allocation")
        n = (qty + LOT_MILLI - 1) // LOT_MILLI
        for i in range(n):
            quantity = qty * (i + 1) // n - qty * i // n
            lot = (period * 1000 if agreements is not None else 0) + i + 1
            order = _order(firm, period, segment, lot, price[segment], quantity)
            queue.append((Fraction(2 * i + 1, 2 * n), segment, order))
    return [order for _, _, order in sorted(queue, key=lambda x: x[:2])]


def fulfill(
    firm,
    period,
    demand_milli,
    backlog,
    available_milli,
    price_cents,
    connected,
    first=1,
    value=None,
):
    """Allocate physical stock FIFO. Summary ordered_milli excludes opening orders."""
    firm = _token(firm)
    _integer(period, first)
    _integer(available_milli)
    if type(connected) is not bool or not isinstance(demand_milli, dict):
        raise ValueError("Expected a boolean connection and demand by segment")
    if isinstance(price_cents, dict):
        if price_cents.keys() != demand_milli.keys():
            raise ValueError("Segment prices must cover the current market")
        for amount in price_cents.values():
            _integer(amount, 1)
    else:
        _integer(price_cents, 1)
        price_cents = dict.fromkeys(demand_milli, price_cents)
    _validate_backlog(firm, period, backlog, first)
    fresh = _new_orders(firm, period, demand_milli, price_cents, (value or {}).get("agreements"))
    opening = sum(o["open_milli"] for o in backlog)
    ordered = sum(demand_milli.values())
    # Manual paperwork delays 6% of work even below the warehouse ceiling.
    capacity = (
        CONNECTED_LIMIT
        if connected
        else min(MANUAL_LIMIT, ((opening + ordered) * 94 + 99) // 100)
    )
    damage_interval = 500 if connected else 100
    if value is not None:
        if not connected:
            # Local route planning still works when the automated order feed is unavailable.
            capacity += round(
                (min(MANUAL_LIMIT, opening + ordered) - capacity) * value["routing"]
            )
        damage_interval = round(
            damage_interval * (1 + value["routing"] + 0.5 * value["learning"])
        )
    policy = (value or {}).get("specialist")
    if policy and connected:
        from . import specialist_workflows
        dispatch = specialist_workflows.prioritize(fresh, value["agreements"], policy)
        # Inspection takes up to 5% of dispatch time. At full coverage it
        # intercepts three of every four residual defects before dispatch.
        inspection = policy["coverage"] if policy["product"] == "knowledge" else 0
        capacity = round(capacity * (1 - 0.05 * inspection))
        damage_interval = round(damage_interval / (1 - 0.75 * inspection))
    else:
        dispatch = fresh
    # Allocate stock in dispatch priority order. Keep the original intake
    # sequence for acceptance dates, promises, damage rounding and backlog.
    allocations = {}
    for order in backlog + dispatch:
        qty = order["open_milli"]
        reserved = min(qty, available_milli)
        available_milli -= reserved
        picked = min(reserved, capacity)
        capacity -= picked
        allocations[order["order_id"]] = reserved, picked
    rows, carry = [], []
    shipped = returned = 0
    for order in backlog + fresh:
        qty = order["open_milli"]
        reserved, picked = allocations[order["order_id"]]
        shipped += picked
        # Round across all dispatches so splitting a lot cannot erase damage.
        damaged = shipped // damage_interval - returned
        returned += damaged
        left = qty - picked
        waiting = left if order["origin"] == period else 0
        if waiting:
            carry.append(dict(order, open_milli=waiting))
        rows.append(
            dict(
                order,
                ordered_milli=qty,
                reserved_milli=reserved,
                picked_milli=picked,
                shipped_milli=picked,
                cancelled_milli=left - waiting,
                open_milli=waiting,
                returned_milli=damaged,
                shipment_id=_shipment(order["order_id"], period) if picked else None,
            )
        )
    return dict(
        rows=rows,
        backlog=carry,
        ordered_milli=ordered,
        shipped_milli=shipped,
        open_milli=sum(o["open_milli"] for o in carry),
        cancelled_milli=sum(r["cancelled_milli"] for r in rows),
        returned_milli=returned,
        opening_milli=opening,
    )
