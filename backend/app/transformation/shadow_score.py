"""Experimental W22H scorecard. Never writes grades, company state or market inputs."""

from statistics import mean
from .invoice_register import SCALE


def bounded(value, low, high):
    return min(1.0, max(0.0, (value - low) / (high - low)))


def renewals(records):
    """Volume-weighted agreement acceptance over at most four competed closes."""
    offered = kept = 0
    for r in records[-4:]:
        for group in r["operating_value"]["agreements"].values():
            for offer in group:
                qty = offer["quantity_milli"]
                offered += qty
                if offer["status"] == "Renewed":
                    kept += qty
    return dict(
        offered=offered, kept=kept, rate=kept / offered if offered >= 1000 else None
    )


def launch(records):
    """Recognize only assessed spot shipments, using each order's original quote."""
    current = records[-1]
    assessed = current["processes"]["assessed"]
    by_round = {r["round"]: r for r in records}
    from .customer_value import allocate

    units = premium = contribution = 0
    for r in records[-2:]:
        lines = r["payables"]["sales"]["rows"]
        net = {
            x["shipment_id"]: x["net_cents"] for x in r["payables"]["sales"]["invoices"]
        }
        costs = (
            r["payables"]["stock"]["cogs_cents"],
            round(r["income_statement"]["flex_cost"] * SCALE),
            round(r["ops"]["unit_run_cost"] * SCALE),
        )
        for line, material, flex, run in zip(
            lines, *(allocate(amount, lines) for amount in costs), strict=True
        ):
            if assessed.get(line["shipment_id"]) != "On time":
                continue
            origin = by_round.get(line["origin"])
            if not origin:
                continue
            key = line["segment"]
            quote = origin["segment_offers"][key]
            terms = quote.get("commitment") or {}
            if not terms.get("released"):
                continue
            if any(
                a["customer"] == line["customer"] and a["status"] == "Renewed"
                for a in origin["operating_value"]["agreements"][key]
            ):
                continue
            kept = line["shipped_milli"] - line["returned_milli"]
            contribution += net[line["shipment_id"]] - material - flex - run
            units += kept
            reference = quote["price"] / quote["price_factor"]
            ordinary = round(
                (quote["price"] - reference * terms["innovation_premium"]) * SCALE
            )
            premium += round(max(0, line["price_cents"] - ordinary) * kept / 1000)
    return dict(kept=units, premium_cents=premium, shipment_margin_cents=contribution)


def outcomes(start, records, retention):
    r = records[-1]
    k = r["kpis"]
    segments = {}
    for key, row in r["commercial"].items():
        base = start["shares"][key]
        segments[key] = dict(
            penetration=row["penetration"],
            change=row["penetration"] - base
            if row["penetration"] is not None
            else None,
            contribution_cents=row["contribution_cents"],
            retention=row["retention"],
        )
    repeat = sum(
        x["contribution_cents"]
        for x in r["customers"]["activity"]
        if x["outcome"] == "Renewed"
    )
    return dict(
        cost=dict(unit_cost=k["cost_kwh"], production_yield=k["yield"]),
        innovation=launch(records),
        customers=dict(**retention, repeat_cents=repeat),
        segments=segments,
    )


def calculate(start, records):
    """Score one close from reconciled history. Strategic outcomes have no grade weight."""
    r = records[-1]
    base = start["kpis"]["revenue_growth"]
    if base <= 0 or start["round"] != 0 or r["round"] != len(records):
        raise ValueError(
            "Expected positive handover revenue and complete scored history"
        )
    profit = r["income_statement"]["net_income"]
    retention = renewals(records)
    # Missing evidence is neutral. Never infer full retention from an empty book.
    retained = (
        bounded(retention["rate"], 0.60, 1) if retention["rate"] is not None else 0.5
    )
    idx = r["kpi_indices"]
    financial = dict(
        growth=bounded(r["revenue"] / base, 0.7, 2),
        margin=bounded(r["kpis"]["op_margin"], 0, 0.25),
        profit=bounded(profit / base, -0.05, 0.20),
        unit_cost=idx["cost_kwh"],
    )
    p = dict(
        r["perspectives"],
        financial=mean(financial.values()),
        customer=0.25 * idx["share"]
        + 0.15 * idx["fill"]
        + 0.20 * idx["on_time"]
        + 0.25 * idx["nps"]
        + 0.15 * retained,
    )
    return dict(
        score=mean(p.values()),
        perspectives=p,
        financial=financial,
        net_income=profit,
        base_sales=base,
        retention_index=retained,
        outcomes=outcomes(start, records, retention),
    )


def close(history):
    start = next(r for r in history if r["round"] == 0)
    records = [r for r in history if r["round"] > 0]
    current = calculate(start, records)
    current["cumulative"] = mean(
        [r["shadow_score"]["score"] for r in records[:-1]] + [current["score"]]
    )
    return current
