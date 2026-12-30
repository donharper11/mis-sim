"""Raw and finished stock at quarterly weighted-average material cost.

Quantities are thousandths of a unit and values are USD cents. Only a physical
count corrects the warehouse record. The material ledger follows actual stock.
"""

from .invoice_register import SCALE


def initial():
    return dict(
        raw_milli=0,
        recorded_milli=0,
        raw_cents=0,
        finished_milli=0,
        finished_cents=0,
        last_count=None,
    )


def _nonnegative(*values):
    if any(type(x) is not int or x < 0 for x in values):
        raise ValueError("Stock quantities and values require nonnegative integers")


def validate(stock, period, first=1):
    if type(period) is not int or period < first:
        raise ValueError("Invalid stock period")
    if not isinstance(stock, dict) or stock.keys() != initial().keys():
        raise ValueError("Invalid inventory fields")
    if type(stock["recorded_milli"]) is not int:
        raise ValueError("Recorded stock must be an integer")
    counted = stock["last_count"]
    if counted is not None and (type(counted) is not int or not 1 <= counted <= period):
        raise ValueError("Invalid count period")
    for kind in ("raw", "finished"):
        volume, cents = stock[kind + "_milli"], stock[kind + "_cents"]
        _nonnegative(volume, cents)
        if not volume and cents:
            raise ValueError("Empty stock cannot retain a material value")


def _cost(quantity, available, cents):
    """Round the extended cost half up once, leaving any residual in stock."""
    if quantity > available:
        raise ValueError("Insufficient physical stock")
    return (quantity * cents + available // 2) // available if quantity else 0


def move(
    opening,
    *,
    period,
    received_milli,
    recorded_receipts_milli,
    received_cents,
    issued_milli,
    produced_milli,
    sold_milli,
    counted,
    unit="milli",
    first=1,
):
    """Receive, issue, finish, sell, then optionally count. Return a fresh state."""
    validate(opening, period, first)
    if unit != "milli" or type(counted) is not bool:
        raise ValueError("Expected milli units and a boolean count decision")
    if opening["last_count"] == period:
        raise ValueError("Opening count must precede this period")
    _nonnegative(
        received_milli,
        recorded_receipts_milli,
        received_cents,
        issued_milli,
        produced_milli,
        sold_milli,
    )
    if not received_milli and received_cents:
        raise ValueError("Material value without a physical receipt")
    if produced_milli > issued_milli or (issued_milli and not produced_milli):
        raise ValueError("Invalid material yield")

    raw = opening["raw_milli"] + received_milli
    raw_cost = opening["raw_cents"] + received_cents
    issued = _cost(issued_milli, raw, raw_cost)
    finished = opening["finished_milli"] + produced_milli
    finished_cost = opening["finished_cents"] + issued
    cogs = _cost(sold_milli, finished, finished_cost)

    # An inaccurate record can go negative. It never authorizes a physical issue.
    recorded = opening["recorded_milli"] + recorded_receipts_milli - issued_milli
    actual = raw - issued_milli
    variance = actual - recorded if counted else None
    closing = dict(
        raw_milli=actual,
        recorded_milli=actual if counted else recorded,
        raw_cents=raw_cost - issued,
        finished_milli=finished - sold_milli,
        finished_cents=finished_cost - cogs,
        last_count=period if counted else opening["last_count"],
    )
    return closing, variance, issued, cogs


def check_ledger(firm, period, stock, received_cents, cogs_cents):
    """Tie material value to the balance sheet and each movement to one journal."""
    validate(
        stock, period, (getattr(firm, "register", None) or {}).get("first_period", 1)
    )
    _nonnegative(received_cents, cogs_cents)
    ledger = firm.ledger
    if (
        round(ledger.balance("inventory") * SCALE)
        != stock["raw_cents"] + stock["finished_cents"]
    ):
        raise ValueError("Inventory ledger differs from raw and finished stock")

    expected = {}
    if received_cents:
        expected["production"] = {
            "inventory": received_cents,
            "receipt_accrual": -received_cents,
        }
    if cogs_cents:
        expected["cogs"] = {"materials_cogs": cogs_cents, "inventory": -cogs_cents}
    for entry in ledger.round_entries(period):
        category = entry["category"]
        lines = entry["lines"]
        if category not in ("production", "cogs") and not any(
            account in ("inventory", "materials_cogs") for account, _ in lines
        ):
            continue
        required = expected.pop(category, None)
        if (
            not required
            or len(lines) != 2
            or {account: round(amount * SCALE) for account, amount in lines} != required
        ):
            raise ValueError("Duplicate or incorrect material posting")
    if expected:
        raise ValueError("Missing material posting")
