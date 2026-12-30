"""Enterprise v3 operating economics. Ledger units are millions of USD."""

from .ledger import OPERATING_COST_LINES


def quote(history, margin, market_price, proposed, market):
    """Estimate cost per kept unit across one complete seasonal cycle."""
    window = history[-4:]
    units = (
        sum(
            x["payables"]["sales"]["shipped_milli"]
            - x["payables"]["sales"]["returned_milli"]
            for x in window
        )
        / 1000
    )
    costs = sum(
        x["income_statement"][line] for x in window for line in OPERATING_COST_LINES
    )
    if not 0 <= margin < 1 or market_price <= 0:
        raise ValueError("Invalid margin policy")
    target = costs / units / (1 - margin) if units > 0 else None
    floor = min(
        market["price_factor_max"],
        max(market["price_factor_min"], target / market_price if target else 0),
    )
    return dict(
        target=target,
        floor=floor,
        proposed=proposed * market_price,
        margin=margin,
        reference=market_price,
        units=units,
        costs=costs,
    )
