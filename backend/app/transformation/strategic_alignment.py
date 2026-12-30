"""Strategic use of a configured capability after business unit adoption."""

from . import erp_routes, implementation, portfolio

# Some catalogue entries carry a weight of 1.0. Bound their influence
# at the same level as a specialist product with a 0.14 objective weight.
MAX_FIT = 0.14


def interruption(product, delivery):
    state = delivery.modules
    if product in state["offline"]:
        return product
    module = portfolio.MODULES[product]
    if module is portfolio.CRM:
        feed, issue = erp_routes.dispatch_status(state, delivery)
        return issue if feed else "file"
    if module.measure in ("production", "shortage", "returns"):
        return erp_routes.unavailable(state, delivery, ("inventory",), 0)
    if product == "ai_invoice" and delivery.down(product, 0):
        return product
    if module.measure in ("agent", "suppliers"):
        return delivery.issue(0) or ("file" if delivery.path == "file" else None)
    if product in implementation.REPORTING:
        # Check the last completed refresh, never the end of this round.
        last = state["database_refresh"].get(product, state.get("refresh", 0))
        if last < delivery.t - 1:
            return "stale"
        if delivery.state["route"] != "auto":
            return "file"
        outage = erp_routes.unavailable(state, delivery, ("orders", "inventory"), 0)
        if outage:
            return outage
    if product == "integration" or product in implementation.REPORTING:
        if "integration" not in state["services"]:
            return "file"
        return delivery.link_issue(0)
    return None


def match(pack, firm, product, family_fit, t, delivery):
    """Take a single best joint fit. Multiple objectives cannot stack."""
    weights = pack["options"][product].get("objective_fit") or {}
    fits = pack["strategies"][firm.strategy]["objective_fit"]
    joint = {
        k: min(MAX_FIT, weights.get(k, 0)) * fits.get(k, 0) for k in firm.objectives
    }
    if not joint or max(joint.values()) <= 0 or not family_fit:
        return None
    objective = max(joint, key=joint.get)
    blocked = (
        "transition"
        if t <= max(firm.strategy_disruption_until, firm.objective_disruption_until)
        else interruption(product, delivery)
    )
    return dict(
        objective=objective,
        blocked=blocked,
        rate=0 if blocked else joint[objective] / MAX_FIT * family_fit,
        gains={},
        account_use={},
    )


def apply(match, cap, adopted, configured):
    # Only the winning application's own adopted offer qualifies. Hires,
    # external bonuses and other suppliers cannot multiply its contribution.
    aligned = min(adopted, configured) * match["rate"]
    if cap in ("customer_360", "sales_pipeline"):
        # Qualified account coverage remains monotone at capability saturation.
        match["account_use"][cap] = aligned
    extra = min(1 - adopted, aligned)
    if extra > 0:
        match["gains"][cap] = extra
    return adopted + extra


def follow_up(meta):
    """Additional account coverage needs records and pipeline in the same application."""
    return max(
        (
            min(gains.get("customer_360", 0), gains.get("sales_pipeline", 0))
            for option in meta.values()
            for gains in [option.get("alignment", {}).get("account_use", {})]
        ),
        default=0,
    )
