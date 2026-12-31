"""W20–22. Coordinate quarterly sales and plant decisions using closed records."""

from . import (
    assurance,
    erp_routes,
    implementation,
    strategic_alignment,
    training_audience,
)
from .invoice_register import SCALE

# Use the actual register owner or a deployed service, never a pooled capability.
ANALYTICS = {
    "power_bi": "visual_analytics",
    "tableau": "visual_analytics",
    "bi_olap": "reporting_olap",
    "decision_modeler": "dss_decision_support",
    "ml_forecast": "demand_forecasting",
}
DECISIONS = "improved_decision_making"
INNOVATION = "innovation"
EFFICIENCY = "operational_excellence"
INTIMACY = "customer_supplier_intimacy"


def participation(option, unit, targets, capability):
    """One staff population, with distinct constraints on execution and authority."""
    trained = training_audience.effective_share(option, targets)
    skilled = min(option.licences, unit["adoption"]) * trained
    configured = min(
        1,
        (option.caps.get(capability, 0) + option.addon_caps.get(capability, 0))
        * option.tier_effect,
    )
    limits = dict(
        staff=skilled,
        capability=configured,
        redesign=option.redesign / 100,
        authority=option.rights / 100,
    )
    limit = min(limits, key=limits.get)
    return dict(**limits, binding=limit, share=limits[limit])


def capability(firm, delivery, units, product, department, name):
    option = firm.options.get(product)
    reason = None
    if not option or option.live_age(delivery.t) is None:
        reason = "Not live"
    elif not implementation.allowed(firm.register, product, name):
        reason = "Not deployed or host unavailable"
    elif product in implementation.REPORTING:
        # The register has already been refreshed at close during audit.
        # Use the independently saved opening evidence in both paths.
        last = firm.records[-1]["implementations"]
        if last["refresh"] < delivery.t - 1:
            reason = "Stale reporting data"
        elif delivery.state["route"] != "auto":
            reason = "File transfer only"
        elif product in ("ml_forecast", "bi_olap") and not (
            {"warehouse", "lake"} & delivery.modules["services"].keys()
            if product == "ml_forecast"
            else "warehouse" in delivery.modules["services"]
        ):
            reason = "Data service not activated"
    else:
        reason = strategic_alignment.interruption(product, delivery)
    result = dict(
        product=product,
        capability_name=name,
        department=department,
        blocked=reason,
        share=0,
    )
    if not reason:
        result.update(
            participation(option, units[department], firm.train_existing_targets, name)
        )
        if not result["share"]:
            result["blocked"] = result["binding"]
    return result


def launch_segments(history, segments):
    """Start with the most quality-sensitive segment. Expand after a fulfilled trial."""
    first = max(segments, key=lambda s: (s["weights"]["quality"], s["key"]))["key"]
    prior = history[-1]
    if prior.get("assurance_launch") == "staged":
        trial = prior["segment_offers"][first].get("commitment")
        lines = [
            r
            for r in prior["payables"]["sales"]["rows"]
            if r["segment"] == first and r["origin"] == prior["round"]
        ]
        if (
            trial
            and trial.get("quality", 0) > 0
            and lines
            and all(r["ordered_milli"] == r["shipped_milli"] for r in lines)
        ):
            return sorted(s["key"] for s in segments)
    return [first]


def prepare(pack, firm, delivery, units, specialist, processes):
    """Read the opening state only. No current market share, orders or supply draws."""
    state = delivery.modules
    prior = firm.records[-1]
    if (
        specialist
        and specialist["product"] == "knowledge"
        and firm.assurance_launch == "staged"
    ):
        specialist["launch_segments"] = launch_segments(firm.records, pack["segments"])
    stock = state["books"]["inventory"]["owner"]
    orders = state["books"]["orders"]["owner"]
    feed, issue = erp_routes.dispatch_status(state, delivery)
    block = None
    if delivery.t <= max(
        firm.strategy_disruption_until, firm.objective_disruption_until
    ):
        block = "Strategy transition"
    elif not feed or stock == "legacy" or "integration" not in state["services"]:
        block = "Connected order and inventory registers required"
    else:
        block = issue or delivery.link_issue(0)

    def role(key, department, cap):
        return capability(firm, delivery, units, key, department, cap)

    plant = (
        role(stock, "outbound_logistics", "demand_forecasting")
        if stock == "scm_suite"
        else role(stock, "operations", "mrp_planning")
    )
    analysts = [
        role(k, "sales_marketing", name)
        for k, name in ANALYTICS.items()
        if k in firm.options
    ]
    best = max(analysts, key=lambda r: r["share"], default=None)
    functions = dict(
        plant=plant,
        analytics=analysts,
        design=role("knowledge", "operations", "knowledge_mgmt"),
        dispatch=role("siemens_mes", "operations", "production_execution"),
        accounts=role(orders, "sales_marketing", "sales_pipeline")
        if orders in ("salesforce", "hubspot")
        else None,
    )

    rules = {}

    def authorize(objective, source, applicable=True):
        reason = block
        if objective not in firm.objectives:
            reason = "Objective not selected"
        elif not applicable:
            reason = "Outside strategy"
        elif not source:
            reason = "Required application missing"
        elif not reason:
            reason = plant["blocked"] or source["blocked"]
        share = 0 if reason else min(plant["share"], source["share"])
        limiting = plant if not source or plant["share"] <= source["share"] else source
        rules[objective] = dict(
            source=source and source["product"],
            blocked=reason,
            share=share,
            limiting_product=limiting["product"] if not reason else None,
            constraint=limiting["binding"] if not reason else None,
        )
        return share

    authorize(DECISIONS, best)
    launch = authorize(
        INNOVATION, functions["design"], firm.strategy == "differentiation"
    )
    schedule = authorize(
        EFFICIENCY, functions["dispatch"], firm.strategy == "cost_leadership"
    )
    accounts = authorize(
        INTIMACY, functions["accounts"], firm.strategy in (INTIMACY, "focus_strategy")
    )
    if firm.strategy == "focus_strategy" and not firm.focus_segment and accounts:
        rules[INTIMACY].update(
            share=0, blocked="No niche declared", constraint=None, limiting_product=None
        )
        accounts = 0
    from . import operations

    if pack.get(operations.COMMERCIAL):
        rules[DECISIONS]["adaptive"] = True
        if specialist and specialist["product"] == "knowledge":
            from .commercial import develop

            specialist["development"] = develop(pack, firm, specialist, launch)
        if specialist and specialist["product"] == "scm_suite" and specialist["target"]:
            target = specialist["target"]
            deals = {
                x["customer"]: x
                for x in processes["renewals"]["queue"]
                if x["segment"] == target
            }
            margin = {}
            for rec in firm.records[-2:]:
                for x in rec.get("customers", {}).get("activity", []):
                    buyer = x["customer"]
                    if (
                        buyer in deals
                        and x["order_id"] == deals[buyer]["order"]
                        and x["ordered_milli"]
                        and x["shipped_milli"]
                    ):
                        margin[buyer] = x["contribution_cents"] / x["ordered_milli"]
            processes["renewals"]["niche"] = dict(
                margin=margin,
                segment=specialist["target"],
                availability=specialist["availability"] if not block else 0,
            )
    # Plan for the demonstrated quality gap on the previous shipment mix.
    # Buyer choice is independent and actual demand can be lower or higher.
    launch_lots = {}
    if launch and specialist:
        strategy = pack["strategies"][firm.strategy]
        for seg in pack["segments"]:
            proof = assurance.offer(firm.records, specialist, seg, strategy)
            if proof["quality"] > 0:
                gap = max(
                    0,
                    seg["ideals"]["quality"] - prior["customer_attributes"]["quality"],
                )
                launch_lots[seg["key"]] = int(
                    launch * proof["proof_milli"] * gap * seg["weights"]["quality"]
                )
    rules[INNOVATION]["lots"] = launch_lots
    # Cover repeat overtime in regular production only to the extent last
    # quarter's plant needed flex and this quarter's schedule releases time.
    schedule_minutes = processes["schedule"]["saved_minutes"]
    overtime = round(prior["ops"]["flex_up"] * 1000)
    recovered = int(
        processes["schedule"]["capacity_gain"]
        * pack["constants"]["plant"]["capacity0"]
        * 1000
    )
    rules[EFFICIENCY].update(overtime_milli=overtime, saved_minutes=schedule_minutes)
    # Sales can brief dispatch on accounts with resolved issues or niche
    # customers with a late/damaged delivery. Never pre-book a new order.
    cases = {}
    if accounts:
        for row in processes["renewals"]["queue"]:
            if firm.strategy == "focus_strategy":
                if not firm.focus_segment or row["segment"] != firm.focus_segment:
                    continue
                quantity = row["actionable"]
            else:
                quantity = row["resolved"]
            if quantity:
                cases[row["order"]] = int(quantity * accounts)
    rules[INTIMACY]["cases"] = cases
    requests = dict(
        innovation=sum(launch_lots.values()),
        operational_excellence=int(min(overtime, recovered) * schedule),
        customer_supplier_intimacy=sum(cases.values()),
    )
    # The same finished stock can protect against several risks. Reserve
    # once, without repeating the W18 niche reserve or consuming future cash.
    existing = (specialist or {}).get("buffer_milli", 0)
    cost = round(prior["ops"]["material_per_unit"] * SCALE)
    cash = max(0, round(prior["balance_sheet"]["cash"] * SCALE))
    affordable = cash * 1000 // cost if cost > 0 else 0
    if firm.assurance_launch == "capacity" and firm.strategy == "differentiation":
        from .commercial import capacity_review

        gate = capacity_review(prior, specialist, requests[INNOVATION], affordable)
        specialist["capacity_review"] = gate
        for project in specialist["development"].values():
            project["released"] *= gate["share"]
        requests[INNOVATION] = gate["allowed"]
    reserve = max(existing, min(affordable, max(requests.values())))
    return dict(
        period=delivery.t,
        prior_round=prior["round"],
        blocked=block,
        functions=functions,
        rules=rules,
        requests=requests,
        niche_milli=existing,
        affordable_milli=affordable,
        reserve_milli=reserve,
    )


def seasonal(plan, history, planning, payables):
    """Blend a seasonal naive forecast into the next close, never the current one."""
    if not planning or len(history) < 3:
        return plan
    share = planning["rules"][DECISIONS]["share"]
    if not share:
        return plan
    if payables["delivery"]["pending"] or not payables["sales"]["connected"]:
        return dict(plan, deferred="Incomplete feed at close")
    prior = history[-3]
    if prior["round"] != plan["period"] - 4:
        raise ValueError("Incorrect seasonal source")
    seasonal = prior["payables"]["sales"]["ordered_milli"]
    base = plan["forecast_milli"]
    result = dict(
        plan,
        base_milli=base,
        seasonal_milli=seasonal,
        seasonal_period=prior["round"],
        seasonal_share=share,
        forecast_milli=round(base + (seasonal - base) * share),
    )

    if planning["rules"][DECISIONS].get("adaptive"):
        from .commercial import adapt

        return adapt(result, history, payables["sales"]["ordered_milli"], share)
    return result


def summary(record, block, labels):
    """Use closed information only. Keep raw order and buyer IDs out of the dashboard."""
    plan = record["operating_value"]["planning"]

    def label(key):
        return block["options"].get(key, {}).get("name", key)

    decisions = []
    for key in record["objectives"]:
        rule = plan["rules"][key]
        decisions.append(
            dict(
                name=labels[key],
                source=label(rule["source"]),
                blocked=rule["blocked"]
                or (record["outlook"].get("deferred") if key == DECISIONS else None),
                constraint=rule["constraint"],
                limiting_product=label(rule["limiting_product"]),
                share=rule["share"],
                request=plan["requests"].get(key),
            )
        )
    outlook = record["outlook"]
    extra = {}
    if "commercial" in record:
        specialist = record["operating_value"]["specialist"] or {}
        segments = []
        for seg in block["segments"]:
            key = seg["key"]
            project = specialist.get("development", {}).get(key)
            offer = record["segment_offers"][key].get("commitment") or {}
            segments.append(
                dict(
                    name=seg["name"],
                    target=record.get("focus_segment") == key,
                    **record["commercial"][key],
                    project=project,
                    premium=offer.get("innovation_premium", 0),
                )
            )
        extra = dict(
            capacity=specialist.get("capacity_review"),
            segments=segments,
            adjusted=outlook.get("adjusted_milli"),
            weight=outlook.get("seasonal_share"),
            samples=outlook.get("samples"),
        )
    return dict(
        **extra,
        actions=decisions,
        reserve=plan["reserve_milli"],
        niche=plan["niche_milli"],
        stock=label(plan["functions"]["plant"]["product"]),
        launch=record["assurance_launch"]
        if record["strategy"] == "differentiation"
        else None,
        forecast=outlook["forecast_milli"]
        if record["round"] < block["meta"]["rounds"]
        else None,
        base=outlook.get("base_milli"),
        seasonal=outlook.get("seasonal_milli"),
        actual=record["ops"]["production"],
        planned=record["ops"]["p0_planned"],
    )
