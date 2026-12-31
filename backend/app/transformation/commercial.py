"""Commercial execution pilot. No score weights or direct ledger postings."""

from . import assurance, customer_value
from .invoice_register import SCALE


def service(processes):
    """Evaluate the same assessed orders as churn. Remedies cannot replace goods."""
    queue = processes["renewals"]["queue"]
    due = sum(x["ordered"] for x in queue)
    if not due:
        return dict(reliable=0.8, recovered=0, experience=0.8)
    reliable = max(0, 1 - sum(x["exposed"] + x["handled"] for x in queue) / due)
    recovered = min(
        1 - reliable, sum(x["handled"] + x["resolved"] for x in queue) / due
    )
    return dict(reliable=reliable, recovered=recovered, experience=reliable + recovered)


def develop(pack, firm, policy, share):
    """One design cycle per segment. Last close's tested work can be released today."""
    prior = firm.records[-1]
    last = prior.get("operating_value", {}).get("specialist") or {}
    previous = last.get("development", {})
    strategy = pack["strategies"][firm.strategy]
    projects = {}
    for seg in pack["segments"]:
        key = seg["key"]
        rows = [r for r in prior["payables"]["sales"]["rows"] if r["segment"] == key]
        due = sum(r["ordered_milli"] for r in rows)
        kept = sum(r["shipped_milli"] - r["returned_milli"] for r in rows)
        proof = assurance.offer(firm.records, policy, seg, strategy)
        progress = previous.get(key, {}).get("completed", 0)
        # A full team can review one portfolio per quarter. Unserved customers
        # cannot validate a release. Reuse the previous design after an outage.
        effort = share * kept / due if due and policy["coverage"] else 0
        release = min(progress, share, proof["quality"]) if proof["proof_milli"] else 0
        projects[key] = dict(
            completed=min(1, progress + effort),
            released=release,
            reviewed_milli=round(effort * due),
        )
    return projects


def innovation(history, policy, segment, strategy):
    release = policy.get("development", {}).get(segment["key"], {}).get("released", 0)
    if not release:
        return {}
    # Only the unearned portion of the strategy's existing innovation allowance.
    base = sum(r["customer_attributes"]["innovation"] for r in history[-2:]) / len(
        history[-2:]
    )
    earned = base * (0.25 + 0.75 * min(1, max(0, (base - 0.15) / 0.25)))
    fit = segment["ideals"]["innovation"]
    return dict(
        released=release,
        innovation_premium=release
        * fit
        * (1 - earned)
        * strategy["price_policy"]["innovation_premium"],
    )


def close(record, pack):
    """Reconcile realized outcomes to the customer subledger, including backlog."""
    from .competition import segment_potential

    t = record["round"]
    sales = record["payables"]["sales"]["rows"]
    by_customer = {
        x["customer"]: x["segment"]
        for x in sales + record["processes"]["renewals"]["queue"]
    }
    variable = list(
        customer_value.allocate(round(record["ops"]["unit_run_cost"] * SCALE), sales)
    )
    results = {}
    for seg in pack["segments"]:
        key = seg["key"]
        buyers = [
            x
            for x in record["customers"]["activity"]
            if by_customer.get(x["customer"]) == key
        ]
        offered = sum(x["committed_milli"] for x in buyers)
        retained = sum(
            x["committed_milli"] for x in buyers if x["outcome"] == "Renewed"
        )
        orders = sum(x["ordered_milli"] for x in buyers)
        market = segment_potential(pack, seg, t) * 1000
        run = sum(c for row, c in zip(sales, variable) if row["segment"] == key)
        results[key] = dict(
            orders_milli=orders,
            offered_milli=offered,
            retained_milli=retained,
            penetration=orders / market if market else None,
            retention=retained / offered if offered else None,
            sales_cents=sum(x["sales_cents"] for x in buyers),
            contribution_cents=sum(x["contribution_cents"] for x in buyers) - run,
            run_cents=run,
        )
    if sum(x["contribution_cents"] + x["run_cents"] for x in results.values()) != sum(
        x["contribution_cents"] for x in record["customers"]["activity"]
    ):
        raise ValueError("Unassigned customer contribution")
    return results


def adapt(plan, history, current, share):
    """Backtest the seasonal change versus the base plan on up to four closes."""
    volumes = [r["payables"]["sales"]["ordered_milli"] for r in history] + [current]

    def candidate(i):
        # Last year's quarter-to-quarter change, anchored to current volume.
        return max(0, volumes[i - 1] + volumes[i - 4] - volumes[i - 5])

    sample = range(max(5, len(volumes) - 4), len(volumes))
    if not sample:
        return plan
    base_error = seasonal_error = 0
    for i in sample:
        prior = history[i - 1]["outlook"]
        base_error += abs(volumes[i] - prior.get("base_milli", prior["forecast_milli"]))
        seasonal_error += abs(volumes[i] - candidate(i))
    weight = share * max(0, 1 - seasonal_error / base_error) if base_error else 0
    base = plan["base_milli"]
    alt = candidate(len(volumes))
    return dict(
        plan,
        seasonal_share=weight,
        adjusted_milli=alt,
        samples=len(sample),
        base_error=base_error,
        seasonal_error=seasonal_error,
        forecast_milli=round(base + weight * (alt - base)),
    )


def capacity_review(prior, policy, requested, cash_limit):
    """A pre-quote limit using only the last close and the current inspection plan."""
    from .fulfillment import CONNECTED_LIMIT, MANUAL_LIMIT

    sales = prior["payables"]["sales"]
    stock = prior["payables"]["stock"]
    # Receipts are a planning proxy, not guaranteed next-quarter supply.
    raw = stock["recorded_milli"] + stock["received_milli"]
    finished = stock["finished_milli"]
    limits = dict(
        materials=finished + int(raw * prior["kpis"]["yield"]),
        plant=finished + int(1000 * prior["ops"]["capacity_effective"]),
        dispatch=int(CONNECTED_LIMIT * (1 - 0.05 * policy["coverage"]))
        if sales["connected"]
        else MANUAL_LIMIT,
    )
    committed = prior["outlook"]["forecast_milli"] + sales["open_milli"]
    room = {k: max(0, v - committed) for k, v in limits.items()}
    room["cash"] = cash_limit
    binding = min(room, key=room.get)
    allowed = min(requested, room[binding])
    return dict(
        limits=limits,
        committed=committed,
        requested=requested,
        allowed=allowed,
        binding=binding if allowed < requested else "none",
        share=allowed / requested if requested else 0,
    )
