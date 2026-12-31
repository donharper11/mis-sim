"""Commercial assumptions for enterprise sections with a full inherited year."""

from statistics import mean

from .operating_value import experience

SETTING = "market_evidence_v1"


def bounded(value):
    return max(0.0, min(1.0, value))


def evidence(history, strategy, quote, *, coverage=0, cohort=False):
    """Only closed quarters can support a price or reputation claim."""
    recent = history[-2:]
    totals = {key: [0, 0] for key in strategy["segment_affinity"]}
    shipped = returned = 0
    concessions = ordered = 0
    for record in recent:
        sales = record["payables"]["sales"]
        shipped += sales["shipped_milli"]
        returned += sales["returned_milli"]
        for line in sales["rows"]:
            if line["origin"] == record["round"]:
                offset = record["segment_offers"][line["segment"]]["price_offset"]
                concessions += max(0, -offset) * line["ordered_milli"]
                ordered += line["ordered_milli"]
                pair = totals[line["segment"]]
                pair[0] += line["shipped_milli"] - line["returned_milli"]
                pair[1] += line["ordered_milli"]
    # Case benchmarks come from the manual and connected damage rates.
    damage = returned / shipped if shipped else None
    quality = bounded((0.01 - damage) / 0.008) if shipped else 0

    active = [r for r in recent if r["payables"]["sales"]["rows"]]
    service = (
        mean(
            r["operating_value"]["experience"]
            if cohort and r["round"] > 0
            else experience(r, r["capabilities"])["experience"]
            for r in active
        )
        if active
        else None
    )
    innovation = mean(r["customer_attributes"]["innovation"] for r in recent)
    delivery = {
        k: kept / ordered if ordered else None for k, (kept, ordered) in totals.items()
    }
    # Retain a quarter of initial positioning. Full premiums require evidence.
    policy = strategy["price_policy"]
    attrs = {
        key: mean(r["customer_attributes"][key] for r in recent)
        for key in ("quality", "service", "innovation")
    }
    proof = dict(
        quality=quality,
        service=bounded((service - 0.5) / 0.3) if service is not None else 0,
        innovation=bounded((innovation - 0.15) / 0.25),
    )
    premium = sum(
        policy[key + "_premium"] * attrs[key] * (0.25 + 0.75 * proof[key])
        for key in attrs
    )
    specialty = dict(
        premium_ess=quality,
        service_industrial=proof["service"],
        innovation_ev=proof["innovation"],
    )
    affinity = {}
    # Positioning reallocates attention across segments. It does not create reach.
    center = mean(strategy["segment_affinity"].values())
    for key, fit in strategy["segment_affinity"].items():
        kept = delivery[key]
        # Volume buyers judge fulfillment. Other buyers also judge their priority.
        reliability = bounded((kept - 0.7) / 0.3) if kept is not None else 0.5
        performance = (
            (reliability + specialty.get(key, reliability)) / 2
            if kept is not None
            else 0.5
        )
        affinity[key] = 1 + 0.30 * (
            (fit - center) * 0.25 + 0.75 * fit * (performance - 0.5)
        )
    # A qualified sales opportunity can recover only unused service pricing
    # headroom, within the strategy ceiling and backed by prior service.
    negotiated = 0
    if coverage and service is not None and ordered:
        earned = attrs["service"] * (0.25 + 0.75 * proof["service"])
        kept_share = sum(pair[0] for pair in totals.values()) / ordered
        negotiated = (
            policy["service_premium"]
            * (1 - earned)
            * bounded(coverage)
            * bounded(kept_share)
            * proof["service"]
        )
        premium += negotiated
    # Count the firm's usual segment discounts toward its savings commitment.
    concessions = concessions / ordered if ordered else 0
    headroom = max(0, 1 - quote["floor"]) if quote["units"] else 0
    discount = max(0, policy["pass_through"] * headroom - concessions)
    return dict(
        **(dict(coverage=coverage, negotiated=negotiated) if coverage else {}),
        concessions=concessions,
        discount=discount,
        delivery=delivery,
        damage=damage,
        service=service,
        innovation=innovation,
        premium=premium,
        affinity=affinity,
    )
