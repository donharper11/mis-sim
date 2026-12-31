"""Read-only cross-check of the Quellis 0.9 v7 score from one closed checkpoint."""

from app import scorecard_weights
from math import isclose, isfinite

from . import customer_value, market_evidence, process_rules, measured, operations, strategic_alignment
from .competition import _active_program_rows
from .invoice_register import SCALE

# Independent review contract. Each bound is ordered from zero to full credit.
SCALES = {
    "financial": {
        "revenue_growth": (
            0.35,
            0.7,
            1.5,
            "Finance",
            "Accounting",
            "Net sales / starting revenue",
            "Sales invoices and credits",
        ),
        "op_margin": (
            0.35,
            0,
            0.15,
            "Finance",
            "Accounting",
            "Operating profit / net sales",
            "Income statement before change expense",
        ),
        "cost_kwh": (
            0.30,
            90,
            58,
            "Production",
            "Accounting",
            "Material cost of sales plus plant conversion, scaled by 1,000 / units shipped",
            "Stock issue and plant costs",
        ),
    },
    "customer": {
        "share": (
            0.25,
            0.5,
            2,
            "Sales",
            "Market model",
            "Demand won as a share of total demand / starting share",
            "Segment demand before fulfillment",
        ),
        "fill": (
            0.15,
            0.5,
            1,
            "Sales",
            "Transactions",
            "Units shipped / opening backlog and new orders",
            "Order book including cancellations in demand (thousandths)",
        ),
        "on_time": (
            0.20,
            0.7,
            0.98,
            "Logistics",
            "Estimate",
            "Planning and transport capability, adjusted for drift and supply shortages",
            "Capability model, independent of delivery dates",
        ),
        "nps": (
            0.25,
            -10,
            72,
            "Service",
            "Estimate",
            "12 plus up to 60 points for service capability",
            "Service model without customer surveys",
        ),
        "churn": (
            0.15,
            0.09,
            0.02,
            "Service",
            "Estimate",
            "Retention capability adjusted for unfilled orders and fatigue",
            "Customer retention model",
        ),
    },
    "internal": {
        "yield": (
            0.18,
            0.8,
            0.96,
            "Production",
            "Estimate",
            "88% plus process and quality effects, less drift",
            "Plant model used to size material issues",
        ),
        "ap_match": (
            0.12,
            0.6,
            0.97,
            "Finance",
            "Transactions",
            "Correct first-pass matches / all new invoices",
            "Invoice operations, including referrals",
        ),
        "close_days": (
            0.12,
            16,
            4,
            "Finance",
            "Estimate",
            "12 days less consolidation and reporting gains, plus drift",
            "Finance capability model",
        ),
        "forecast_accuracy": (
            0.15,
            0.2,
            0.95,
            "Planning",
            "Estimate",
            "35% plus up to 55 percentage points from planning tools",
            "Planning input used to generate the forecast",
        ),
        "uptime": (
            0.13,
            0.9,
            0.995,
            "IT",
            "Estimate",
            "93% plus monitoring and redundancy effects, less drift",
            "Capacity model without measured outage duration",
        ),
        "inventory_turns": (
            0.12,
            3,
            30,
            "Warehouse",
            "Transactions",
            "Shipments / average opening and closing finished stock, capped at 30",
            "Physical stock movements (thousandths)",
        ),
        "supplier_fill": (
            0.10,
            0.7,
            1,
            "Purchasing",
            "Transactions",
            "Regular physical receipts / quantity requested, capped at 100%",
            "Supplier allocations and receipts excluding spot buys (thousandths)",
        ),
        "inventory_accuracy": (
            0.08,
            0.7,
            0.99,
            "Warehouse",
            "Estimate",
            "85% plus inventory system effects, less drift",
            "Capability model independent of physical count differences",
        ),
    },
    "learning": {
        "trained": (
            0.20,
            0,
            1,
            "HR",
            "Estimate",
            "Best training coverage per unit weighted by users, plus learning tools",
            "Training decisions including deployed and pending purchases",
        ),
        "turnover": (
            0.20,
            0.07,
            0.02,
            "HR",
            "Estimate",
            "4.5% adjusted for trust, fit, fatigue, programmes and HR tools",
            "Workforce model without employee exit records",
        ),
        "trust": (
            0.25,
            0.3,
            0.85,
            "HR",
            "Unit model",
            "User-weighted trust / total users",
            "Business unit responses",
        ),
        "dq_index": (
            0.20,
            0.72,
            1,
            "Data management",
            "Estimate",
            "Average of 1 minus twice each entity error rate, floored at 30% per entity",
            "Master data error model",
        ),
        "change_health": (
            0.15,
            0.5,
            1,
            "HR",
            "Unit model",
            "1 minus half the user-weighted fatigue level",
            "Business unit change load",
        ),
    },
}


def check(actual, expected, label):
    if not isfinite(actual) or not isclose(
        actual, expected, rel_tol=1e-10, abs_tol=1e-10
    ):
        raise ValueError(f"Score evidence mismatch for {label}")


def clamp(v, low=0, high=1):
    return min(high, max(low, v))


def model(pack, firm, record, supply, fill, prior=None, records=None):
    """Rebuild proxies from effective capabilities and closing business unit state."""
    cap = record["capabilities"]
    units = record["units"]
    users = sum(u["users"] for u in units.values())

    def mean(field):
        return sum(u[field] * u["users"] for u in units.values()) / users

    def effect(**weights):
        return min(1, sum(cap.get(k, 0) * w for k, w in weights.items()))

    def drift(key, rate):
        return max(0, record["round"] - 1) * rate if cap.get(key, 0) < 0.15 else 0

    programs = _active_program_rows(pack, firm, record["round"])
    coverage = 0
    for k, u in units.items():
        training = [firm.train_existing] + [
            o.train for o in firm.options.values() if o.unit_scope.get(k, 0) > 0
        ]
        coverage += u["users"] * clamp(max(training))
    trust, fatigue = mean("trust"), mean("fatigue")
    service = min(
        1,
        effect(
            service_case_mgmt=0.32,
            customer_360=0.26,
            customer_portal=0.16,
            customer_analytics=0.10,
            servitization=0.08,
            enterprise_collaboration=0.10,
            knowledge_mgmt=0.06,
        )
        / 0.60,
    )
    calibrated = (
        pack.get("module_implementation") in (2, 3, 4)
        and record["round"] > 0
        and prior is not None
    )
    if calibrated:
        # Rebuild from the prior order lines independently of the quarterly totals.
        lines = prior["payables"]["sales"]["rows"]
        due = sum(row["ordered_milli"] for row in lines)
        good = sum(row["shipped_milli"] - row["returned_milli"] for row in lines)
        reliable = good * prior["kpis"]["on_time"] / due if due else 0.8
        recovery = (
            (1 - reliable)
            * effect(service_case_mgmt=0.50, customer_360=0.30, customer_portal=0.20)
            if due
            else 0
        )
        if pack.get(operations.PROCESSES):
            from copy import copy, deepcopy
            from .receipt_delivery import Delivery
            snapshot = copy(firm)
            snapshot.register = deepcopy(firm.register)
            snapshot.records = records or [prior]
            delivery = Delivery(snapshot, record["round"], None, record["external_effects"].get("receipt_conditions"),
                                continuity=pack.get(operations.CONTINUITY, False))
            expected = process_rules.plan(snapshot, delivery, units, cap, cohort=pack.get(operations.COMMERCIAL, False))
            if pack.get(operations.CUSTOMERS):
                customer_value.prioritize(expected["renewals"],prior)
            if pack.get(operations.SPECIALISTS):
                from . import specialist_workflows
                policy = specialist_workflows.plan(snapshot, delivery, units, pack["strategies"][firm.strategy],
                                                    commitments=pack.get(operations.COMMITMENTS, False))
                if pack.get(operations.COMMITMENTS):
                    if record["focus_segment"] != firm.focus_segment:
                        raise ValueError("Focus declaration differs from saved segment")
                    issue = delivery.link_issue(0) if "integration" in delivery.modules["services"] else None
                    for window in {row["window"] for row in record["payables"]["rows"]}:
                        delivery.issue(window)
                    if record["connector"] != dict(issue=issue, retries=sorted(delivery.retries)):
                        raise ValueError("Connector recovery differs from operating evidence")
                    ops = record["ops"]
                    stock = ops["forecast"] * pack["constants"]["plant"]["safety_stock"]
                    reserve = (policy or {}).get("buffer_milli", 0)
                    if pack.get(operations.PLANNING):
                        from .joint_planning import prepare
                        evidence = prepare(pack, snapshot, delivery, units, policy, expected)
                        if (record["assurance_launch"] != firm.assurance_launch
                                or record["operating_value"]["planning"] != evidence):
                            raise ValueError("Joint planning differs from closed evidence")
                        reserve = evidence["reserve_milli"]
                    stock += reserve / 1000
                    backlog = record["payables"]["sales"]["opening_milli"] / 1000
                    planned = max(0, ops["forecast"] + stock + backlog - ops["begin_inventory"])
                    check(ops["p0_planned"], min(planned, ops["capacity_effective"]), "niche production plan")
                if record["operating_value"]["specialist"] != policy:
                    raise ValueError("Specialist policy differs from closed orders")
            if expected["renewals"] != record["processes"]["renewals"]:
                raise ValueError("Renewal queue differs from prior orders")
            if pack.get(operations.COMMERCIAL):
                from .commercial import service as cohort_service
                cohort = cohort_service(expected)
                reliable, recovery = cohort["reliable"], cohort["recovered"]
            elif due:
                recovery = min(1-reliable, recovery + sum(row["resolved"] for row in expected["renewals"]["queue"]) / due)
        experience = reliable + recovery
        for k, v in dict(
            reliable=reliable,
            recovered=recovery,
            experience=experience,
            recruiting=effect(recruiting=1, hr_core=0.5),
            learning=effect(learning_mgmt=1, hr_core=0.5),
            routing=effect(transport_management=1, inventory_tracking=0.5),
            reminders=effect(gl_consolidation=1, budgeting_planning=0.5),
        ).items():
            check(record["operating_value"][k], v, k)
        service = clamp(experience - 0.50)
    inventory = effect(
        inventory_tracking=0.60,
        master_data_mgmt=0.25,
        mrp_planning=0.15,
        dss_decision_support=0.10,
        data_store=0.05,
        nosql_store=0.05,
        big_data_processing=0.04,
    )
    delivery = effect(
        mrp_planning=0.35,
        transport_management=0.25,
        inventory_tracking=0.20,
        process_automation=0.08,
        digital_twin=0.05,
    )
    retention = effect(ai_churn_prediction=0.40, customer_360=0.30)
    hr = effect(
        hr_core=0.008,
        recruiting=0.006,
        learning_mgmt=0.006,
        knowledge_mgmt=0.003,
        enterprise_collaboration=0.003,
    )
    values = dict(
        trust=trust,
        change_health=clamp(1 - 0.5 * fatigue),
        dq_index=sum(max(0.30, 1 - 2 * v) for v in firm.err.values()) / len(firm.err),
        turnover=clamp(
            0.045
            - 0.04 * max(0, trust - 0.5)
            - 0.02 * mean("fit")
            + 0.008 * fatigue
            - hr
            - sum(p.get("turnover_bonus") or 0 for p in programs),
            0.02,
            0.09,
        ),
        trained=clamp(
            coverage / users
            + effect(learning_mgmt=0.10, knowledge_mgmt=0.05, hr_core=0.05)
        ),
        uptime=clamp(
            0.93
            + 0.065 * effect(it_monitoring=0.5, platform_redundancy=0.5)
            - drift("platform_redundancy", 0.004),
            0.85,
            0.998,
        ),
        inventory_accuracy=clamp(
            0.85 + 0.14 * inventory - drift("inventory_tracking", 0.005), 0.70, 0.99
        ),
        forecast_accuracy=clamp(
            0.35
            + 0.55
            * effect(
                demand_forecasting=0.5,
                sales_pipeline=0.2,
                reporting_olap=0.12,
                data_store=0.10,
                dss_decision_support=0.08,
                visual_analytics=0.10,
                data_mining=0.10,
                big_data_processing=0.08,
                budgeting_planning=0.06,
                nosql_store=0.05,
                enterprise_collaboration=0.04,
                knowledge_mgmt=0.03,
            ),
            0.30,
            0.95,
        ),
        close_days=clamp(
            12
            - 8
            * effect(
                gl_consolidation=0.55,
                data_integration=0.20,
                reporting_olap=0.25,
                ess_executive=0.08,
                visual_analytics=0.10,
                budgeting_planning=0.08,
                data_mining=0.05,
            )
            + drift("gl_consolidation", 0.3),
            4,
            16,
        ),
        nps=12 + 60 * service,
    )
    values["yield"] = clamp(
        0.88
        + 0.08
        * effect(
            production_execution=0.45,
            quality_spc=0.35,
            ai_vision_quality=0.15,
            process_automation=0.08,
            digital_twin=0.05,
        )
        - (0.003 * max(0, record["round"] - 1) * (1 - cap.get("production_execution", 0))
           if pack.get(operations.OPERATING_RETURNS) else drift("production_execution", 0.003)),
        0.70,
        0.97,
    )
    if calibrated and pack.get(operations.PROCESSES):
        values["nps"] = clamp(172 * experience - 100, -100, 100)
        schedule = expected["schedule"]
        schedule["yield_gain"] = (0.97 - values["yield"]) * schedule["scrap_recovery"]
        actual = dict(record["processes"]["schedule"])
        check(actual.pop("yield_gain"), schedule["yield_gain"], "material savings")
        values["yield"] += schedule.pop("yield_gain")
        if actual != schedule:
            raise ValueError("Production plan differs from prior lots")
    for p in programs:
        for k, delta in (p.get("kpi_effects") or {}).items():
            if k in values:
                values[k] += delta
    values["on_time"] = clamp(
        0.82
        + 0.16 * min(1, delivery + 0.2 * inventory)
        - drift("mrp_planning", 0.012)
        - 0.05 * max(0, 1 - supply),
        0.5,
        0.995,
    )
    values["churn"] = clamp(
        0.06
        - 0.04 * min(1, retention + 0.30 * service)
        + 0.02 * (1 - fill)
        + 0.008 * fatigue,
        0.02,
        0.12,
    )
    if calibrated:
        values["churn"] = clamp(
            0.06
            - 0.04 * effect(ai_churn_prediction=0.40)
            + 0.04 * (0.80 - experience)
            + 0.008 * fatigue,
            0.02,
            0.12,
        )
    if calibrated and pack.get(operations.PROCESSES):
        base_capacity = pack["constants"]["plant"]["capacity0"] * values["uptime"]
        expected_days = process_rules.dispatch_days(schedule, record["ops"]["capacity_effective"],
                                                     record["ops"]["production"], base_capacity)
        if expected_days != record["payables"]["advance_days"]:
            raise ValueError("Dispatch time differs from available plant hours")
        values["churn"] = process_rules.churn(expected, values["churn"])
    return values, {
        "trust": (mean("trust") * users, users),
        "dq_index": (values["dq_index"] * len(firm.err), len(firm.err)),
    }


def audit(section, firm, history):
    pack = section.pack
    t = section.round_no
    r = history[-1][1]
    if (
        pack.get(operations.SETTING) not in operations.PEOPLE_PROFILES
        or [n for n, _ in history]
        != list(range(-3 if pack.get("legacy_year") else 1, t + 1))
        or any(rec["firm"] != firm.key or rec["round"] != n for n, rec in history)
    ):
        raise ValueError("Wrong score checkpoint")
    if pack.get("module_implementation") in (3, 4) and t > 0 and len(history) > 1:
        # Reconcile the quote against closed profit statements and individual shipments.
        q = r["economics"]
        margin = pack["strategies"][r["strategy"]]["price_policy"]["min_margin"]
        market = pack["constants"]["market"]
        reference = market["reference_price"] * (1 - market["price_decline"]) ** (t - 1)
        window = history[-5:-1]
        units = (
            sum(
                row["shipped_milli"] - row["returned_milli"]
                for _, rec in window
                for row in rec["payables"]["sales"]["rows"]
            )
            / 1000
        )
        costs = sum(
            rec["income_statement"]["revenue"]
            - rec["income_statement"]["operating_profit"]
            for _, rec in window
        )
        for key, expected in dict(
            costs=costs, units=units, margin=margin, reference=reference
        ).items():
            check(q[key], expected, key)
        if units:
            check(q["target"], costs / (units * (1 - margin)), "target price")
        elif q["target"] is not None:
            raise ValueError("No historical shipments to price")
        floor = min(
            market["price_factor_max"],
            max(market["price_factor_min"], (q["target"] or 0) / reference),
        )
        check(q["floor"], floor, "margin floor")
        if pack.get(market_evidence.SETTING):
            strategy = pack["strategies"][r["strategy"]]
            proof = market_evidence.evidence(
                [rec for _, rec in window], strategy, q,
                cohort=pack.get(operations.COMMERCIAL, False),
                coverage=strategic_alignment.follow_up(r.get("option_meta", {})))
            proposed = 1 + proof["premium"] - proof["discount"]
            if proof != r.get("market_evidence"):
                raise ValueError("Commercial evidence differs from previous closes")
            proposed = clamp(proposed, market["price_factor_min"], market["price_factor_max"])
            check(q["proposed"], reference * proposed, "commercial price")
            if r["segment_offers"].keys() != proof["affinity"].keys():
                raise ValueError("Missing segment quotes")
            base = max(floor, proposed)
            demand = r["demand_by_segment"]
            volume = sum(demand.values())
            total = 0
            for key, offer in r["segment_offers"].items():
                offset = firm.segment_offers.get(key, {}).get("price_offset", 0)
                check(offer["price_offset"], offset, "segment terms")
                expected_price = (clamp(base + offset, floor, market["price_factor_max"])
                                  if offer["presence"] else base)
                if pack.get(operations.COMMITMENTS) and offer["presence"]:
                    from .specialist_workflows import terms
                    segment = next(s for s in pack["segments"] if s["key"] == key)
                    expected_terms = terms([rec for _, rec in window], r["operating_value"]["specialist"],
                                           segment, strategy, expected_price, market)
                    if offer.get("commitment") != expected_terms:
                        raise ValueError("Segment terms differ from closed shipment evidence")
                    if expected_terms:
                        expected_price = min(market["price_factor_max"], expected_price + expected_terms["premium"])
                check(offer["price_factor"], expected_price, "segment quote")
                total += expected_price * demand[key]
            check(r["price_factor"], total / volume if volume > 1e-9 else base, "average market quote")
        for offer in r["segment_offers"].values():
            if (
                offer["price_factor"] + 1e-10 < floor
                or offer["price_factor"] > market["price_factor_max"] + 1e-10
            ):
                raise ValueError("Offer outside pricing policy")
            check(offer["price"], reference * offer["price_factor"], "quoted price")
    if pack.get(operations.CUSTOMERS) and t > 0:
        from .competition import segment_potential

        for seg in pack["segments"]:
            key = seg["key"]
            share = r["bridges"]["share"]["segments"][key]["share_prev"]
            budget = int(
                seg["inertia"] * share * segment_potential(pack, seg, t) * 1000
            )
            expected = customer_value.terms(
                history[-2][1],
                r["processes"]["renewals"],
                seg,
                budget,
                r["segment_offers"][key]["price"],
                reference,
                market["price_factor_max"],
                t,
            )
            if expected != r["operating_value"]["agreements"][key]:
                raise ValueError("Customer agreements do not reconcile")
        if pack.get(operations.COMMERCIAL):
            from .commercial import close
            if r.get("commercial") != close(r, pack):
                raise ValueError("Commercial outcomes differ from transactions")
        if not customer_value.reconciles(r["customers"], customer_value.close(history[-2][1], r)):
            raise ValueError("Customer contributions differ from transactions")
    p = r["payables"]
    sales, stock = p["sales"], p["stock"]
    if p["period"] != t or p["version"] != 7 or r["kpi_contributions"]["ap_match"]:
        raise ValueError("Stale or duplicate AP benefit")
    from . import invoice_controls

    control = pack.get(operations.SETTING) == operations.CONTROL_PROFILE
    ap_index = 0.5
    ap_rate = 0.7
    prefix = []
    for _, rec in history:
        ap = rec["payables"]
        invoices = ap["rows"]
        for x in invoices:
            correct = (
                x["cleared"]
                and x["amount"] == x["accepted"]
                and x["billed"] == x["received"]
            )
            if x["first"] != correct:
                raise ValueError("Incorrect first-pass classification")
        matches = sum(x["first"] for x in invoices)
        if matches != ap["matched"] or len({x["ref"] for x in invoices}) != len(
            invoices
        ):
            raise ValueError("Unreconciled invoice count")
        if invoices:
            ap_rate = matches / len(invoices)
            check(ap["rate"], ap_rate, "match rate")
        elif ap["rate"] is not None:
            raise ValueError("Unexpected match rate")
        if control:
            calculated, _, _ = invoice_controls.measure(ap, ap_index, prefix)
            prefix.append(rec)
            if calculated != ap.get("controls"):
                raise ValueError("Unreconciled invoice controls")
            ap_index = calculated["score"]
        elif "controls" in ap:
            raise ValueError("Unexpected invoice controls")
        check(rec["kpis"]["ap_match"], ap_index if control else ap_rate, "AP history")
    check(firm.ap_last_rate, ap_rate, "AP checkpoint")
    due = sales["ordered_milli"] + sales["opening_milli"]
    shipped = sales["shipped_milli"]
    check(stock["sold_milli"], shipped, "shipments")
    for field, expected in (("shipped_milli", shipped), ("ordered_milli", due)):
        check(sum(row[field] for row in sales["rows"]), expected, field)
    for field in ("gross_cents", "credit_cents"):
        check(sum(row[field] for row in sales["invoices"]), sales[field], field)
    avg = (stock["finished_open_milli"] + stock["finished_milli"]) / 2
    received = sum(x["received"] for x in invoices if x["supplier"] != "flex")
    ordered = sum(s["want"] for s in r["suppliers"].values()) * 1000
    supply = min(1, received / ordered) if ordered else 1
    fill = shipped / due if due else 1
    values, pairs = model(
        pack, firm, r, supply, fill, history[-2][1] if len(history) > 1 else None,
        [rec for _,rec in history[:-1]]
    )
    revenue = (sales["gross_cents"] - sales["credit_cents"]) / SCALE
    check(sales["revenue_cents"] / SCALE, revenue, "net sales")
    income = r["income_statement"]
    check(income["revenue"], revenue, "revenue")
    costs = (
        "materials_cogs",
        "fixed_conversion",
        "unit_run_cost",
        "it_opex",
        "inventory_carry",
        "flex_cost",
        "depreciation",
    )
    for account in costs:
        posted = sum(
            amount
            for entry in r["ledger_entries"]
            for name, amount in entry["lines"]
            if name == account
        )
        check(posted, income[account], account)
    profit = revenue - sum(income[k] for k in costs)
    check(income["operating_profit"], profit, "profit")
    cost = (stock["cogs_cents"] / SCALE + r["ops"]["fixed_conversion"]) * 1000
    demand = sum(r["demand_by_segment"].values())
    market = sum(section.prev_potential.values())
    values.update(
        revenue_growth=revenue,
        op_margin=profit / revenue if revenue > 0 else 0,
        cost_kwh=cost / (shipped / 1000) if shipped else 90,
        share=demand / market,
        fill=fill,
        ap_match=ap_rate,
        inventory_turns=min(30, shipped / avg) if avg else (30 if shipped else 0),
        supplier_fill=supply,
    )
    pairs.update(
        revenue_growth=(revenue, firm.start_revenue),
        share=(values["share"], firm.start_share),
        op_margin=(profit, revenue),
        cost_kwh=(cost, shipped / 1000),
        fill=(shipped, due),
        ap_match=(matches, len(invoices)),
        inventory_turns=(shipped, avg),
        supplier_fill=(received, ordered),
    )
    notes = {
        "ap_match": "No new invoices. Prior rate carried forward."
        if t > 1
        else "No invoices. Opening rate of 70% retained.",
        "op_margin": "No sales. Margin set to zero.",
        "cost_kwh": "No shipments. Cost set to $90.",
        "fill": "No orders due. Full credit.",
        "supplier_fill": "No requests. Full credit.",
        "inventory_turns": "No average stock. 30 with shipments, otherwise zero.",
    }
    observations = {}
    if pack.get(operations.SETTING) in operations.MEASURED_PROFILES:
        observations, plan = measured.calculate(
            pack,
            firm,
            [rec for _, rec in history[:-1]],
            r["units"],
            p,
            r["capabilities"],
            t,
            planning=r.get("operating_value", {}).get("planning"),
        )
        if pack.get(operations.TRAINED_USE) and r.get("training_summary") != observations["trained"]["summary"]:
            raise ValueError("Training summary differs from operational evidence")
        if r["outlook"] != plan or any(
            r["kpi_contributions"].get(key) for key in observations
        ):
            raise ValueError("Unreconciled demand plan or duplicated measured benefit")
        check(
            r["ops"]["forecast"],
            observations["forecast_accuracy"]["details"][0]["Forecast units"],
            "frozen forecast",
        )
        check(
            observations["ap_match"]["value"],
            ap_index if control else ap_rate,
            "invoice evidence",
        )
        if "processes" in r and r["processes"]["assessed"] != process_rules.assessed(observations["on_time"]["details"]):
            raise ValueError("Service evidence differs from shipment dates")
        for key, item in observations.items():
            values[key] = item["value"]
            pairs[key] = (item["numerator"], item["denominator"])
    rows = []
    perspectives = {}
    weights = pack["perspectives"]
    if (
        weights != dict.fromkeys(SCALES, 0.25)
        or not all(
            set(x) == set(values) for x in (pack["kpis"], r["kpis"], r["kpi_indices"])
        )
        or set(r["perspectives"]) != set(weights)
    ):
        raise ValueError("Unexpected score definition")
    chosen = scorecard_weights.fractions(firm.bsc, weights) if firm.bsc else weights
    card = scorecard_weights.company_card(r, weights)
    if card["weights"] != chosen or ("perspective_weights" in r and "company_scorecard" in r):
        raise ValueError("Scorecard weights differ from the closed decision")
    # Historical results from before the split retain their original basis.
    weights = r.get("perspective_weights", weights)
    deltas = r["external_effects"].get("kpi_deltas") or {}
    for group, items in SCALES.items():
        total = 0
        for k, (weight, low, high, owner, kind, formula, source) in items.items():
            if k in observations:
                kind, formula, source = measured.LABELS[k]
                low, high = measured.BOUNDS.get(k, (low, high))
                if k == "trained" and pack.get(operations.TRAINED_USE):
                    from .trained_use import LABEL
                    kind, formula, source = LABEL
                if control and k == "ap_match":
                    kind, formula, source = invoice_controls.LABEL
                    low, high = 0, 1
            if "operating_value" in r and k in ("nps", "churn"):
                source = "Previous orders, returns and delivery performance. Service recovery is estimated."
                formula = (
                    "12 plus 60 times estimated experience above 50%, floored at 12"
                    if k == "nps"
                    else "6% adjusted for prior experience, fatigue and retention analytics"
                )
            if k == "yield" and pack.get(operations.OPERATING_RETURNS):
                formula = ("88% plus process and quality effects. Each elapsed round costs 0.3 percentage "
                           "points of yield. Effective production execution offsets that loss proportionally.")
            if "processes" in r and k in ("yield", "churn", "nps"):
                source = "Previous order lines and deployed systems. Outcomes are modeled."
                if k == "yield":
                    formula += " Regrouping lots recovers up to half the remaining gap to 97%."
                elif k == "churn":
                    formula = "2% plus 20% of unresolved order volume, capped at 12% per segment. Weighted by new order volume. Prior experience applies without orders."
                else:
                    formula = "72% of satisfied volume recommends the firm. Unresolved volume detracts. The remaining customers are passive."
            if "processes" in r and k == "on_time":
                formula += " Unused setup time can recover delayed dispatches."
                if "customers" in r:
                    formula += " Paid priority carriage shortens transit by two days."
            if k == "uptime" and pack.get(operations.WORKLOAD_HOSTS):
                state = r.get("implementations", {})
                host = state.get("workloads", {}).get("inventory")
                if host:
                    label = pack["options"][host]["name"]
                    source = label + (" was unavailable at opening." if host in state["offline"] else " hosts the inventory register.")
                else:
                    source = "Inventory has no team-managed host. Unassigned capacity and invoice hosting do not increase plant uptime."
            spec = pack["kpis"][k]
            relative = {"share": "share", "revenue_growth": "revenue"}.get(k)
            if (
                spec["weight"],
                spec["low"],
                spec["high"],
                spec["perspective"],
                spec.get("relative"),
                spec.get("higher_is_better", True),
            ) != (weight, low, high, group, relative, high > low):
                raise ValueError("Changed score scale " + k)
            n, d = pairs.get(k, (None, None))
            status = (
                notes.get(k, "Zero baseline. Input set to zero.")
                if d == 0
                else "Current quarter"
            )
            if k in observations:
                status = observations[k]["status"]
            delta = (
                float(deltas.get(k, 0))
                if k != "ap_match" and k not in observations
                else 0
            )
            if delta:
                status += f" · external adjustment {delta:+g}"
            raw = values[k] + delta
            check(r["kpis"][k], raw, k)
            value = (raw / d if d else 0) if relative else raw
            index = clamp((value - low) / (high - low))
            check(r["kpi_indices"][k], index, k + " index")
            total += index * weight
            rows.append(
                dict(
                    **(
                        {"details": observations[k]["details"]}
                        if k in observations
                        else {}
                    ),
                    **({"market": dict(r["market_evidence"],
                        floor=r["economics"]["floor"], price=r["price_factor"],
                        **({"service_target": True} if pack.get(operations.OPERATING_RETURNS) else {}),
                        strategy=pack["strategies"][r["strategy"]]["name"],
                        segments={seg["key"]:seg["name"] for seg in pack["segments"]})}
                        if k=="op_margin" and pack.get(market_evidence.SETTING) and t>0 and len(history)>1 else {}),
                    key=k,
                    name=spec["name"],
                    perspective=group,
                    owner=owner,
                    kind=kind,
                    formula=formula,
                    source=source,
                    raw=raw,
                    numerator=n,
                    denominator=d,
                    status=status,
                    value=value,
                    low=low,
                    high=high,
                    weight=weight,
                    index=index,
                    points=index * weight * weights[group] * 100,
                )
            )
        check(r["perspectives"][group], total, group)
        perspectives[group] = total
    score = sum(perspectives[g] * weights[g] for g in weights)
    check(r["firm_score"], score, "firm score")
    check(card["score"], sum(perspectives[g] * chosen[g] for g in chosen), "company score")
    extra = {}
    if pack.get(operations.SHADOW) and t > 0:
        from . import shadow_score
        result = shadow_score.close([rec for _,rec in history])
        if result != r.get("shadow_score"):
            raise ValueError("Outcome scorecard differs from closed evidence")
        extra["shadow"] = dict(result, target=r.get("focus_segment"), names={s["key"]:s["name"] for s in pack["segments"]})
    return dict(
        **extra,
        **({"profile": pack[operations.SETTING]} if observations else {}),
        round_no=t,
        firm_score=score,
        perspectives=perspectives,
        weights=dict(weights),
        rows=rows,
    )


def project(section, firm, history):
    if (
        section.pack.get(operations.SETTING) not in operations.PEOPLE_PROFILES
        or not history
    ):
        return {}
    try:
        return {"score_evidence": audit(section, firm, history)}
    except (LookupError, TypeError, ValueError, ArithmeticError):
        return {"score_evidence": {"round_no": history[-1][0], "unavailable": True}}
