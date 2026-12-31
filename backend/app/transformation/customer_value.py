"""Quarterly supply agreements. Volume is reserved from the existing repeat market."""

from .invoice_register import SCALE

HORIZON = 4
DISCOUNT = 0.02
CASE_COST = 12500  # outside verification, cents per worked account
STARTUP = 0.015  # onboarding as a fraction of the initial order
SUPPORT = 0.02  # priority handling on serviced renewals


def prioritize(renewals, previous):
    """Allocate the same staff minutes by expected contribution exposed."""
    accounts = previous.get("customers", {}).get("accounts", {})
    queue = renewals["queue"]
    for row in queue:
        past = accounts.get(row["customer"])
        row["value_at_risk"] = (
            row["value"]
            if not past
            else past["clv_cents"] * row["actionable"] / row["ordered"]
        )
    queue.sort(key=lambda x: (-x["value_at_risk"], x["order"]))
    renewals["used"] = 0
    for seg in renewals["segments"].values():
        seg["resolved"] = 0
    for row in queue:
        worked = (
            row["value_at_risk"] > 0 and renewals["used"] + 60 <= renewals["minutes"]
        )
        row["resolved"] = row["actionable"] * renewals["rights"] if worked else 0
        if worked:
            renewals["used"] += 60
        renewals["segments"][row["segment"]]["resolved"] += row["resolved"]
    from .process_rules import attrition

    for seg in renewals["segments"].values():
        seg["release"] = attrition(seg["ordered"], seg["exposed"] - seg["resolved"])


def terms(previous, renewals, segment, budget, quote, reference, ceiling, period):
    """Offer expiring agreements first. Never allocate more than the repeat pool."""
    key = segment["key"]
    weight = segment["weights"]["service"]
    price = round(quote * SCALE)
    accounts = previous.get("customers", {}).get("accounts", {})
    queue = [row for row in renewals["queue"] if row["segment"] == key]

    def rank(row):
        account = accounts.get(row["customer"], {})
        return (-account.get("tenure", 0), row["customer"])

    queue.sort(key=rank)
    niche = renewals.get("niche", {})
    if niche.get("segment") == key and niche["availability"]:
        # Only a proven share of the renewal desk can move from seniority
        # to contribution per unit. Use whole appointments and never exceed
        # the protected volume or the finite repeat market.
        remaining = int(budget * niche["availability"])
        selected = set()
        for row in sorted(queue, key=lambda x: -niche["margin"].get(x["customer"], 0)):
            if (
                niche["margin"].get(row["customer"], 0) > 0
                and row["status"] != "Unshipped"
                and 1000 <= row["ordered"] <= remaining
            ):
                selected.add(row["customer"])
                remaining -= row["ordered"]
        queue.sort(key=lambda row: row["customer"] not in selected)
    result = []
    for row in queue:
        if budget < 1000:  # minimum one unit for a quarterly agreement
            break
        customer = row["customer"]
        lot = int(customer.rsplit("-", 1)[1])
        units = min(row["ordered"], budget)
        if units < 1000:
            continue
        budget -= units
        issue = max(0, (row["exposed"] - row["resolved"]) / row["ordered"])
        # Common customer response thresholds across firms. No future sales inputs.
        threshold = ((37 * lot + 17 * period + sum(map(ord, key))) % 100 + 0.5) / 100
        risk = 0.02 + (0.25 + weight) * issue
        accepted = threshold >= risk and row["status"] != "Unshipped"
        # Priority service is a separately costed commitment. Only customers with
        # a proven response or a clean record will pay for it.
        eligible = not renewals["blocked"] and (
            row["resolved"] > 0 or row["exposed"] == 0
        )
        coverage = min(1, 2 * renewals["active"]) * min(
            renewals["rights"], renewals["redesign"]
        )
        uplift = round(price * weight * coverage) if eligible and accepted else 0
        uplift = max(0, min(uplift, round(reference * ceiling * SCALE) - price))
        if uplift <= round((price + uplift) * SUPPORT):
            uplift = 0
        concession = (
            round(price * 0.02 * row["resolved"] / row["ordered"]) if accepted else 0
        )
        result.append(
            dict(
                customer=customer,
                segment=key,
                prior_order=row["order"],
                period=period,
                quantity_milli=units,
                status="Renewed" if accepted else "Lost",
                risk=risk,
                base_cents=price,
                service_cents=uplift,
                concession_cents=concession,
                price_cents=price + uplift - concession,
                lot=lot,
            )
        )
    return result


def clear(seg, potential, previous, choices, firmware, teams, period, ceiling):
    key = seg["key"]
    lam = seg["inertia"]
    released = {k: lam * share * 0.02 for k, share in previous.items()}
    for team in teams:
        fw = firmware[team.key]
        budget = int(lam * previous[team.key] * potential * 1000)
        ref = fw["market_price"]
        offers = terms(
            team.records[-1],
            fw["processes"]["renewals"],
            seg,
            budget,
            ref * fw["segment_offers"][key]["price_factor"],
            ref,
            ceiling,
            period,
        )
        fw["operating_value"].setdefault("agreements", {})[key] = offers
        lost = sum(a["quantity_milli"] for a in offers if a["status"] == "Lost")
        remaining = budget - sum(a["quantity_milli"] for a in offers)
        released[team.key] = (
            (lost + 0.02 * remaining) / (1000 * potential) if potential else 0
        )
    pool = sum(released.values())
    return {k: pool * choices[k] - released[k] for k in choices}


def costs(sales, agreements, renewals, period):
    terms_by_id = {
        a["customer"]: a
        for group in agreements.values()
        for a in group
        if a["status"] == "Renewed"
    }
    charges = {}
    for case in renewals["queue"]:
        if case["resolved"] > 0:
            charges[case["customer"]] = CASE_COST
    for row in sales["rows"]:
        if row["origin"] != period:
            continue
        c = row["customer"]
        agreement = terms_by_id.get(c)
        rate = (
            STARTUP if not agreement else SUPPORT if agreement["service_cents"] else 0
        )
        charges[c] = charges.get(c, 0) + round(
            rate * row["price_cents"] * row["ordered_milli"] / 1000
        )
    return charges


def allocate(amount, rows):
    total = sum(x["shipped_milli"] for x in rows)
    running = paid = 0
    for row in rows:
        running += row["shipped_milli"]
        current = (amount * running + total // 2) // total if total else 0
        yield current - paid
        paid = current


def reconciles(saved, expected):
    """Earlier saves appended expired accounts in process-dependent set order."""

    def canonical(customers):
        # Keep every row so duplicate, missing and altered transactions fail.
        return dict(
            customers,
            activity=sorted(customers["activity"], key=lambda x: x["customer"]),
        )

    return canonical(saved) == canonical(expected)


def close(previous, r):
    """A contribution subledger. Allocate posted expenses once, never post projected value."""
    s = r["payables"]["sales"]
    t = r["round"]
    agreements = r["operating_value"]["agreements"]
    renewals = r["processes"]["renewals"]
    costs_by_customer = costs(s, agreements, renewals, t)
    expense = sum(costs_by_customer.values())
    if expense != r["administration"]["overhead"]["account_service"]:
        raise ValueError("Account expense differs from ledger")
    accounts = dict(previous.get("customers", {}).get("accounts", {}))
    contracts = {a["customer"]: a for group in agreements.values() for a in group}
    period = {}

    def entry(c):
        return period.setdefault(
            c,
            dict(
                customer=c,
                period=t,
                ordered_milli=0,
                shipped_milli=0,
                sales_cents=0,
                collected_cents=0,
                materials_cents=0,
                fulfillment_cents=0,
                service_cost_cents=0,
            ),
        )

    for c, amount in costs_by_customer.items():
        entry(c)["service_cost_cents"] = amount
    for c in contracts:
        entry(c)
    for inv in s["invoices"]:
        entry(inv["customer"])["sales_cents"] += inv["net_cents"]
    for payment in s["collections"]:
        entry(payment["customer"])["collected_cents"] += payment["amount_cents"]
    rows = s["rows"]
    materials = r["payables"]["stock"]["cogs_cents"]
    flex = round(r["income_statement"]["flex_cost"] * SCALE)
    for row, material, handling in zip(
        rows, allocate(materials, rows), allocate(flex, rows), strict=True
    ):
        x = entry(row["customer"])
        if row["origin"] == t:
            x.update(ordered_milli=row["ordered_milli"], order_id=row["order_id"])
        x["shipped_milli"] += row["shipped_milli"]
        x["materials_cents"] += material
        x["fulfillment_cents"] += handling
    # A spot buyer leaves the active book after its single renewal window.
    expired = {x["customer"] for x in renewals["queue"]} - contracts.keys()
    for c in sorted(expired):
        if c in accounts:
            entry(c)
    for c, x in period.items():
        past = accounts.get(c, {})
        deal = contracts.get(c)
        contribution = (
            x["sales_cents"]
            - x["materials_cents"]
            - x["fulfillment_cents"]
            - x["service_cost_cents"]
        )
        cumulative = past.get("realized_cents", 0) + contribution
        tenure = past.get("tenure", 0) + int(bool(x["ordered_milli"]))
        risk = deal["risk"] if deal else past.get("risk", 0.1)
        active = deal["status"] == "Renewed" if deal else past.get("active", True)
        if c in expired:
            active = False
        expected = (
            round(
                cumulative
                / max(1, tenure)
                * sum(((1 - risk) / (1 + DISCOUNT)) ** n for n in range(1, HORIZON + 1))
            )
            if active
            else 0
        )
        accounts[c] = dict(
            tenure=tenure,
            realized_cents=cumulative,
            clv_cents=expected,
            risk=risk,
            active=active,
        )
        x.update(
            contribution_cents=contribution,
            realized_cents=cumulative,
            clv_cents=expected,
            tenure=tenure,
            outcome=deal["status"]
            if deal
            else "New"
            if x["ordered_milli"]
            else "Spot closed"
            if c in expired
            else "Settlement",
            order_id=x.get("order_id"),
            prior_order=deal["prior_order"] if deal else None,
            next_review=t + 1 if x["ordered_milli"] else None,
            committed_milli=deal["quantity_milli"] if deal else 0,
            unit_price_cents=deal["price_cents"] if deal else None,
            service_per_unit_cents=deal["service_cents"] if deal else 0,
            concession_per_unit_cents=deal["concession_cents"] if deal else 0,
        )
    return dict(
        accounts=accounts,
        activity=list(period.values()),
        unallocated_cents=flex if not s["shipped_milli"] else 0,
    )
