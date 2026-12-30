"""Quarterly lot purchasing, first-pass controls and same-round cash settlement."""

from __future__ import annotations

import math
from hashlib import blake2b

from . import periods

POLICIES = {"review": None, "strict": 95, "delegated": 85}
CONTROL_POLICIES = {**POLICIES, "delegated": 80}
REGULAR_MINUTES = 960  # Finance time available for this task after other duties
OVERTIME_CENTS = 75  # per minute


def compare(ordered, received, billed, agreed, price):
    """ERPDB _match_lines, adapted to a single material and integer cents."""
    points = 50 if ordered == received == billed else 30 if received == billed else 10
    gap = abs(price - agreed)
    points += 50 if gap * 1000 <= agreed else 35 if gap * 100 <= 2 * agreed else 10
    return points


def lots(suppliers, required, cents):
    """Share the booked cost over actual call-offs. Quantities in 1/1000 model units."""
    available = sum(s["allocation"] for s in suppliers.values())
    used = min(required, available)
    purchases = []
    for key, s in sorted(suppliers.items()):
        qty = used * s["allocation"] / available if available else 0
        purchases.append((key, s["want"], qty, qty * s["price_multiplier"]))
    if required > available + 1e-9:
        extra = required - available
        purchases.append(
            (
                "flex",
                extra,
                extra,
                extra * (sum(p[3] for p in purchases) / used if used else 1),
            )
        )
    weight = sum(p[3] for p in purchases)
    cumulative = allocated = 0
    for key, want, qty, cost in purchases:
        received = max(1, round(qty * 1000)) if qty else 0
        ordered = max(received, round(want * 1000))
        if not received:
            if ordered:
                yield key, ordered, 0, 0
            continue
        cumulative += cost
        target = round(cents * cumulative / weight)
        # Lots of roughly five material units. Keep partial deliveries explicit.
        n = max(1, math.ceil(received / 5000))
        for i in range(n):

            def part(value):
                return value * (i + 1) // n - value * i // n

            got = part(received)
            yield key, got + part(ordered - received), got, part(target - allocated)
        allocated = target


def effort(row):
    """Invoice work before any exception-specific knowledge and collaboration savings."""
    return (
        (15 if row["actor"] == "Finance" else 1)
        + (0 if row["cleared"] else 12)
        + (20 if row["issue"] else 0)
        + (25 if row["cleared"] and row["issue"] else 0)
        + row.get("extra", 0)
    )


def process(
    *,
    period,
    firm,
    suppliers,
    required,
    cost,
    caps,
    sources,
    uptime,
    quality,
    policy,
    adjustment=0,
    delivery=None,
    receipt_lots=None,
    controls=False,
):
    rows, unfilled = [], []
    if delivery and getattr(delivery, "native", False):
        # Shared stock evidence is limited by actual inventory tracking adoption.
        caps = dict(caps, data_integration=caps.get("inventory_tracking", 0))
        sources = dict(sources, data_integration=delivery.owner)
    if delivery and not delivery.feed:
        caps = {key: value for key, value in caps.items() if key != "data_integration"}
    erp = caps.get("ap_three_way_match", 0)
    ai = caps.get("ai_invoice_matching", 0)
    integration = caps.get("data_integration", 0)
    collaboration = caps.get("supplier_collaboration", 0)
    threshold = (CONTROL_POLICIES if controls else POLICIES)[policy]
    cents = round(cost * 100_000_000)
    purchases = (
        lots(suppliers, required, cents) if receipt_lots is None else receipt_lots
    )
    for i, lot in enumerate(purchases, 1):
        key, ordered, received, accepted = lot[:4]
        dispatched = lot[4] if receipt_lots is not None else received
        ref = f"{firm}-{periods.code(period)}-{i:03}"
        if not received:
            unfilled.append(dict(ref=ref, supplier=key, ordered=ordered))
            continue
        # Identical conditions for equivalent firms. Independent of roster order or prior draws.
        draws = blake2b(f"ap1/{period}/{i}/{key}".encode(), digest_size=16).digest()
        error, capture, availability, route, stale, kind, severity, _ = (
            int.from_bytes(draws[j : j + 2], "big") / 65536 for j in range(0, 16, 2)
        )
        wrong = error < (0.09 + 0.14 * (1 - quality)) * (1 - 0.75 * collaboration)
        billed = received
        amount = accepted
        if dispatched > received:
            # The supplier bills the dispatch. Finance values only the signed delivery.
            billed = dispatched
            amount = round(accepted * billed / received)
        elif wrong and kind < 0.5:
            billed += max(1, round(received * 0.03))
            amount = round(accepted * billed / received)
        elif wrong:
            amount += max(1, round(accepted * (0.015 if severity < 0.6 else 0.05)))
        issue = (
            "Quantity" if billed != received else "Price" if amount != accepted else ""
        )
        evidence = delivery.route(i, ref, received, route < ai) if delivery else {}
        interrupted = evidence.get("interruption")
        online = not interrupted if delivery else availability < uptime
        automated = online and route < erp
        agent = online and route < ai
        actor = "AI" if agent else "ERP" if automated else "Finance"
        # Capture and stale master data affect evidence, never the source documents.
        missing = bool(interrupted) or capture < max(
            0, (0.22 - adjustment) * (1 - integration) * (1 - 0.8 * max(erp, ai))
        )
        linked = agent and not missing and stale < (1 - quality) * (1 - integration)
        observed = amount if linked and issue == "Price" else accepted
        confidence = (
            0
            if missing
            else compare(
                ordered, received, billed, observed * billed, amount * received
            )
        )
        if agent:
            cleared = threshold is not None and confidence >= threshold
        else:
            cleared = not missing and not issue
        first = cleared and not issue
        reason = (
            "Receipt unavailable"
            if missing
            else "Human sign-off required"
            if agent and threshold is None
            else "Below threshold"
            if agent and not cleared
            else "Discrepancy"
            if not cleared
            else "Within policy"
            if agent
            else "Documents agree"
        )
        correction = 20 if issue else 0
        if interrupted:
            reason = "Finance verified original documents after interruption"
        rows.append(
            dict(
                **evidence,
                ref=ref,
                supplier=key,
                ordered=ordered,
                received=received,
                billed=billed,
                accepted=accepted,
                amount=amount,
                observed=observed,
                issue=issue,
                actor=actor,
                online=online,
                confidence=confidence if agent else None,
                cleared=cleared,
                reason=reason,
                first=first,
                manual=15 + correction + 12 * bool(issue),
            )
        )
        rows[-1]["minutes"] = effort(rows[-1])
    if sum(row["accepted"] for row in rows) != cents:
        raise ValueError("AP settlements do not reconcile to production materials")
    minutes = sum(r["minutes"] for r in rows)
    service = delivery.finish(rows) if delivery else None
    if service:
        minutes += service["retry_minutes"]
    matched = sum(r["first"] for r in rows)
    return dict(
        version=1,
        **({"delivery": service} if service else {}),
        period=period,
        rows=rows,
        unfilled=unfilled,
        policy=policy,
        threshold=threshold,
        matched=matched,
        rate=matched / len(rows) if rows else None,
        minutes=minutes,
        manual=sum(r["manual"] for r in rows),
        allowance=REGULAR_MINUTES,
        overtime=max(0, minutes - REGULAR_MINUTES) * OVERTIME_CENTS,
        settled=cents,
        sources={
            k: sources.get(k)
            for k in (
                "ap_three_way_match",
                "ai_invoice_matching",
                "data_integration",
                "supplier_collaboration",
            )
            if caps.get(k)
        },
    )
