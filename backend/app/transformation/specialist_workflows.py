"""W17–18 pilot. Only the last closed order book can inform this quarter's work."""

from . import erp_routes, process_rules


def plan(firm, delivery, units, strategy, *, commitments=False):
    state = delivery.modules
    rows = firm.records[-1]["payables"]["sales"]["rows"]
    if firm.strategy == "differentiation":
        product = "knowledge"
        owner = product in state["services"]
        department, objective = "operations", "innovation"
    elif firm.strategy == "focus_strategy":
        product = "scm_suite"
        owner = state["books"]["inventory"]["owner"] == product
        department, objective = "outbound_logistics", process_rules.INTIMACY
    else:
        return None
    ready = process_rules.readiness(
        firm,
        delivery,
        units,
        product if owner else None,
        department,
        firm.strategy,
        objective,
    )
    feed, issue = erp_routes.dispatch_status(state, delivery)
    ready["blocked"] = ready["blocked"] or issue or (None if feed else "file")
    if product == "knowledge":
        return inspection(rows, ready)
    if commitments:
        from . import niche

        return niche.plan(firm.records[-1], ready, firm.focus_segment, strategy)
    return reservation(rows, ready, strategy["segment_affinity"])


def coverage(ready):
    if ready["blocked"]:
        return 0
    return min(1, ready["active"] * min(ready["rights"], ready["redesign"]))


def inspection(rows, ready):
    """Publish revised packing instructions for product lines with damage credits."""
    complaints = [r for r in rows if r["returned_milli"]]
    affected = {r["segment"] for r in complaints}
    shipped = sum(r["shipped_milli"] for r in rows)
    exposed = sum(r["shipped_milli"] for r in rows if r["segment"] in affected)
    share = coverage(ready) * exposed / shipped if shipped else 0
    return dict(
        **ready,
        product="knowledge",
        coverage=share,
        sources=[r["order_id"] for r in complaints],
    )


def reservation(rows, ready, affinity):
    """Pick the strongest established niche with unfilled demand. Break ties by lost sales."""
    lost = {}
    for row in rows:
        amount = row["ordered_milli"] - row["shipped_milli"]
        key = row["segment"]
        if amount and affinity[key] > sum(affinity.values()) / len(affinity):
            lost[key] = lost.get(key, 0) + amount * row["price_cents"]
    target = max(lost, key=lambda k: (affinity[k], lost[k], k), default=None)
    sources = [
        r
        for r in rows
        if r["segment"] == target and r["ordered_milli"] > r["shipped_milli"]
    ]
    shortage = sum(r["ordered_milli"] - r["shipped_milli"] for r in sources)
    return dict(
        **ready,
        product="scm_suite",
        target=target,
        shortage_milli=shortage,
        coverage=coverage(ready) if shortage else 0,
        sources=[r["order_id"] for r in sources],
    )


def prioritize(fresh, agreements, policy):
    """Move eligible niche orders forward by a fraction of the spot queue.
    A stable merge preserves FIFO within each segment and protects renewals.
    """
    if not policy.get("target") or not policy["coverage"]:
        return fresh
    count = sum(
        a["status"] == "Renewed" for group in agreements.values() for a in group
    )
    spot = fresh[count:]
    lead = int(len(spot) * policy["coverage"])
    ranked = sorted(
        enumerate(spot),
        key=lambda pair: pair[0]
        - (lead if pair[1]["segment"] == policy["target"] else 0),
    )
    return fresh[:count] + [order for _, order in ranked]


def terms(history, policy, segment, strategy, base, market):
    if not policy or policy["blocked"]:
        return None
    if policy["product"] == "knowledge":
        from . import assurance

        evidence = assurance.offer(history, policy, segment, strategy)
        if not evidence["proof_milli"]:
            return None
        from .commercial import innovation

        extra = innovation(history, policy, segment, strategy)
        room = max(0, market["price_factor_max"] - base)
        if extra:
            extra["innovation_premium"] = min(
                extra["innovation_premium"], max(0, room - evidence["premium"])
            )
        return dict(
            evidence,
            **extra,
            premium=min(evidence["premium"], room) + extra.get("innovation_premium", 0),
        )
    if policy["target"] == segment["key"]:
        return dict(availability=policy["availability"], premium=0)
    return None


def apply_terms(row, policy, history, segment, strategy, market):
    offer = terms(history, policy, segment, strategy, row["price_factor"], market)
    if offer is None:
        return
    row["commitment"] = offer
    attrs = row["attrs"]
    # A partial proof applies only to the covered share. Uncovered buyers
    # still see the ordinary offer. Poor fulfillment can reduce confidence.
    if "quality" in offer:
        ideal = segment["ideals"]["quality"]
        if ideal:
            fraction = offer["quality"] / ideal
            attrs["quality"] += max(0, ideal - attrs["quality"]) * fraction
    elif policy["observed_milli"]:
        share = coverage(policy)
        if share:
            delivered = offer["availability"] / share
            target = min(segment["ideals"]["availability"], delivered)
            attrs["availability"] += share * (target - attrs["availability"])
    if offer.get("released"):
        attrs["innovation"] += offer["released"] * max(
            0, segment["ideals"]["innovation"] - attrs["innovation"]
        )
    if offer["premium"]:
        row["price_factor"] = min(
            market["price_factor_max"], row["price_factor"] + offer["premium"]
        )
        attrs["price_value"] = min(
            1, max(0, 0.5 + (1 - row["price_factor"]) * market["price_sensitivity"])
        )
