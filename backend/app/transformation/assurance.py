"""W17B assurance terms for a new quote, based exclusively on closed shipments."""

from statistics import mean

from .market_evidence import bounded


def _coverage(policy):
    if not policy or policy["product"] != "knowledge" or policy["blocked"]:
        return 0.0
    return bounded(policy["coverage"])


def _performance(shipped, returned):
    # Same manual (1%) and connected (0.2%) benchmarks as market_evidence.
    return bounded((0.01 - returned / shipped) / 0.008) if shipped else 0.0


def _headroom(previous, strategy):
    """Subtract the quality component already in the two-quarter base quote."""
    recent = previous[-2:]
    sales = [record["payables"]["sales"] for record in recent]
    performance = _performance(
        sum(s["shipped_milli"] for s in sales),
        sum(s["returned_milli"] for s in sales),
    )
    quality = mean(r["customer_attributes"]["quality"] for r in recent)
    earned = quality * (0.25 + 0.75 * performance)
    return strategy["price_policy"]["quality_premium"] * bounded(1 - earned)


def offer(previous, policy, segment, strategy):
    """Limit assurance to the share both demonstrated and still deliverable."""
    empty = dict(premium=0.0, quality=0.0, proof_milli=0)
    current = _coverage(policy)
    if not previous or not current:
        return empty
    if "launch_segments" in policy and segment["key"] not in policy["launch_segments"]:
        return empty
    last = previous[-1]
    inspected = _coverage(last.get("operating_value", {}).get("specialist"))
    if not inspected:
        return empty
    sales = last["payables"]["sales"]
    if not sales["connected"]:
        return empty
    rows = [r for r in sales["rows"] if r["segment"] == segment["key"]]
    shipped = sum(r["shipped_milli"] for r in rows)
    returned = sum(r["returned_milli"] for r in rows)
    # Fulfillment blends inspection across the warehouse, including backlog.
    proof = round((shipped - returned) * inspected)
    if proof <= 0:
        return empty
    demonstrated = min(current, proof / shipped) * _performance(shipped, returned)
    quality = demonstrated * segment["ideals"]["quality"]
    premium = _headroom(previous, strategy) * segment["weights"]["quality"] * quality
    if "capacity_review" in policy:
        share = policy["capacity_review"]["share"]
        if not share:
            return empty
        premium *= share
        quality *= share
    return dict(premium=premium, quality=quality, proof_milli=proof)
