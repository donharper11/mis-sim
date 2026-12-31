"""W18B. Reserve a declared segment and plan for repeat stock shortages."""

from . import specialist_workflows
from .invoice_register import SCALE


def plan(previous, ready, segment_key, strategy):
    """Use the last close only. The plant still has to buy and make the buffer."""
    if segment_key is None:
        ready = dict(ready, blocked=ready["blocked"] or "No niche declared")
    rows = [
        row
        for row in previous["payables"]["sales"]["rows"]
        if row["segment"] == segment_key
    ]
    short = [row for row in rows if row["ordered_milli"] > row["shipped_milli"]]
    shortage = sum(row["ordered_milli"] - row["shipped_milli"] for row in short)
    due = sum(row["ordered_milli"] for row in rows)
    kept = sum(row["shipped_milli"] - row["returned_milli"] for row in rows)
    share = specialist_workflows.coverage(ready)
    buffer = 0
    if share and shortage:
        # Backorders are already in the base plan. Protect against a repeat
        # stock gap, excluding units reserved but held up at dispatch.
        unit_cost = round(previous["ops"]["material_per_unit"] * SCALE)
        if unit_cost > 0:
            margin = strategy["price_policy"]["min_margin"]
            gap = sum(
                row["ordered_milli"] - row["reserved_milli"]
                for row in short
                if row["price_cents"] * (1 - margin) >= unit_cost
            )
            cash = max(0, round(previous["balance_sheet"]["cash"] * SCALE))
            buffer = min(int(share * gap), cash * 1000 // unit_cost)
    return dict(
        **ready,
        product="scm_suite",
        target=segment_key,
        shortage_milli=shortage,
        coverage=share if shortage else 0,
        sources=[row["order_id"] for row in short],
        buffer_milli=buffer,
        observed_milli=due,
        availability=share * kept / due if due else 0.0,
    )
