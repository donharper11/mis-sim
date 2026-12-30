"""Physical purchases and warehouse observations for the stock pilot.

A supplier allocation is a dispatch. A signed receipt determines the accrual.
The warehouse can copy dispatch quantities instead of the actual delivery.
"""

import math

from . import physical_stock, payables, sales
from .invoice_register import SCALE

COUNT_COST = 250_000


def payment_standing(history):
    """Share of principal due that was paid at the last close, on credit terms.

    The first installment is rounded down in cents. The final installment
    includes any residual cent. An overdue installment remains due until paid,
    including when the goods were received but Finance has not verified them.
    """
    opening = 0.25
    if not history:
        return opening
    prior = history[-1]["payables"]
    credit = prior["credit"]
    paid = sum(p["amount"] for p in credit["payments"])
    late = credit["late_cents"]
    due = 0
    if len(history) >= 2:
        earlier = history[-2]["payables"]
        due = earlier["credit"]["late_cents"] + sum(
            row["accepted"] // 2 for row in earlier["rows"]
        )
    if len(history) >= 3:
        due += sum(
            row["accepted"] - row["accepted"] // 2
            for row in history[-3]["payables"]["rows"]
        )
    if paid != prior["settled"] or min(paid, late) < 0 or paid + late != due:
        raise ValueError("Prior supplier payments do not reconcile to installments due")
    return paid / due if due else opening


def view(stock, commands):
    return dict(
        planned=any(c["op"] == "model_stock_count" for c in commands),
        count_cost=COUNT_COST,
        **{k: stock[k] for k in ("recorded_milli", "finished_milli", "last_count")},
    )


def verify(firm):
    stock = firm.register["stock"]
    physical_stock.validate(stock, max(1, firm.register["period"]))
    if (
        stock["finished_milli"] != round(firm.inventory_units * 1000)
        or stock["raw_cents"] + stock["finished_cents"]
        != round(firm.inventory_value * SCALE)
        or stock["raw_cents"] + stock["finished_cents"]
        != round(firm.ledger.balance("inventory") * SCALE)
        or stock["recorded_milli"] < stock["raw_milli"]
        or (
            stock["last_count"] is not None
            and stock["last_count"] > firm.register["period"]
        )
    ):
        raise ValueError("Opening inventory does not reconcile")


def dispatch(suppliers, period, unit_price):
    """Rotate a 2% short shipment across suppliers, independent of system choices."""
    goods = []
    keys = sorted(suppliers)
    for i, key in enumerate(keys):
        row = suppliers[key]
        sent = round(row["allocation"] * 1000)
        received = sent - (sent // 50 if i == (period - 1) % len(keys) else 0)
        amount = round(received / 1000 * unit_price * row["price_multiplier"] * SCALE)
        goods.extend(split(key, round(row["want"] * 1000), sent, received, amount))
    return goods


def split(key, ordered, sent, received, amount):
    """Divide one shipment into invoice lots, preserving all four controls."""
    if not 0 <= received <= sent <= ordered:
        raise ValueError("Invalid shipment")
    if not received:
        if ordered:
            yield (key, ordered, 0, 0, 0)
        return
    n = math.ceil(received / 5000)
    # Concentrate the shipment shortage in one lot per ten, keeping totals exact.
    affected = math.ceil(n / 10)
    for i in range(n):

        def part(v):
            return v * (i + 1) // n - v * i // n

        actual = part(received)
        missing = sent - received
        dispatched = actual + (
            missing * (i + 1) // affected - missing * i // affected
            if i < affected
            else 0
        )
        yield (key, dispatched + part(ordered - sent), actual, part(amount), dispatched)


def settle(
    team,
    period,
    goods,
    flex,
    planned,
    yield_eff,
    demand,
    spot_price,
    counted,
    inputs,
    *,
    customer_demand=None,
    price=None,
    value=None,
):
    """Issue available material, spot-buy only for flex, and release cost on sale."""
    stock = team.register["stock"]
    on_hand = stock["raw_milli"] + sum(g[2] for g in goods)
    shortage = max(0, math.ceil(planned * 1000 / yield_eff) - on_hand)
    produced = math.floor(flex["production"] * 1000 + 1e-9)
    issued = math.ceil(produced / yield_eff - 1e-9)
    spot = max(0, issued - on_hand)
    if spot:
        if spot > math.ceil(flex["flex_up"] * 1000 / yield_eff + 1e-9):
            raise ValueError("Spot purchase exceeds production flexibility")
        goods.extend(
            split("flex", spot, spot, spot, round(spot / 1000 * spot_price * SCALE))
        )
    available = stock["finished_milli"] + produced
    sold = min(math.floor(demand * 1000 + 1e-9), available)
    if customer_demand is not None:
        customer = sales.process(
            team, period, customer_demand, price, available, inputs["delivery"], value
        )
        sold = customer["shipped_milli"]
    amount = sum(g[3] for g in goods)
    report = payables.process(**inputs, cost=amount / SCALE, receipt_lots=goods)
    received = recorded = 0
    if value is not None:
        value["verified_receipts"] = 0
    for row, g in zip(report["rows"], (g for g in goods if g[2]), strict=True):
        if (row["supplier"], row["ordered"], row["received"], row["accepted"]) != g[:4]:
            raise ValueError("Signed receipt differs from supplier delivery")
        row["warehouse_milli"] = (
            g[2] if row["receipt_path"] in ("integration", "native") else g[4]
        )
        if (
            value is not None
            and row["receipt_path"] not in ("integration", "native")
            and g[4] != g[2]
        ):
            # Scan a throughput-limited share of discrepancies using the signed receipt.
            if (int(row["ref"].rsplit("-", 1)[-1]) * 37 + period * 17) % 100 < value[
                "routing"
            ] * 100:
                row["warehouse_milli"] = g[2]
                value["verified_receipts"] += 1
        received += g[2]
        recorded += row["warehouse_milli"]
    closing, variance, issue_value, cogs = physical_stock.move(
        stock,
        first=team.register.get("first_period", 1),
        period=period,
        received_milli=received,
        recorded_receipts_milli=recorded,
        received_cents=amount,
        issued_milli=issued,
        produced_milli=produced,
        sold_milli=sold,
        counted=counted,
    )
    team.register["stock"] = closing
    report["stock"] = dict(
        period=period,
        opening_milli=stock["recorded_milli"],
        received_milli=recorded,
        issued_milli=issued,
        recorded_milli=closing["recorded_milli"],
        counted=counted,
        variance_milli=variance,
        finished_open_milli=stock["finished_milli"],
        produced_milli=produced,
        sold_milli=sold,
        finished_milli=closing["finished_milli"],
        raw_cents=closing["raw_cents"],
        finished_cents=closing["finished_cents"],
        issued_cents=issue_value,
        cogs_cents=cogs,
        short_milli=shortage,
        flex_milli=spot,
        count_cost=COUNT_COST if counted else 0,
        route="connected"
        if report["delivery"]["route"] in ("integration", "native")
        else "manual",
        received_cents=amount,
    )
    flex.update(
        production=produced / 1000,
        available=available / 1000,
        sold=sold / 1000,
        lost=max(0, demand - sold / 1000),
        end_inventory=closing["finished_milli"] / 1000,
        fill=min(1, sold / 1000 / demand) if demand else 1,
    )
    if customer_demand is not None:
        report["sales"] = customer
        # Unfilled new orders remain open. Count lost units only upon cancellation.
        flex["lost"] = customer["cancelled_milli"] / 1000
        due = customer["opening_milli"] + customer["ordered_milli"]
        flex["fill"] = sold / due if due else 1
    return report
