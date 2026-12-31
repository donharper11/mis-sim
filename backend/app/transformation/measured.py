"""V8 scoring inputs. No new grade is inferred for a prior profile."""

from math import isfinite

from . import operations, periods
from .model import DecisionError

# The position on each scale is clipped to [0,1]. Keep all weights unchanged.
BOUNDS = {
    "forecast_accuracy": (0.70, 1.0),
    "inventory_accuracy": (0.97, 1.0),
    "on_time": (0.0, 0.95),
}
LABELS = {
    "trained": (
        "Coverage estimate",
        "Covered users / total users, with overlapping audiences counted once per unit",
        "Active systems, training scope and licences",
    ),
    "change_health": (
        "Capacity model",
        "User-weighted capacity relative to change load and unfinished Finance work",
        "Unit change plans and Finance work queue",
    ),
    "inventory_accuracy": (
        "Stock audit",
        "Quantity in agreement / quantity exposed before count corrections",
        "Signed receipts, material issues and warehouse records",
    ),
    "on_time": (
        "Simulated deliveries",
        "Units arriving by the promise date / eligible shipped units",
        "Sales orders, shipment history and simulated customer arrivals",
    ),
    "forecast_accuracy": (
        "Transactions",
        "Smaller of forecast and orders / larger of the two",
        "Prior demand plan and new customer orders, excluding backlog",
    ),
    "ap_match": (
        "Transactions",
        "Correct first passes / new invoices including referrals",
        "Invoice approvals and reversals. Only the 60% floor counts toward grades.",
    ),
}


def scoring_pack(block):
    specs = dict(block["kpis"])
    for key, (low, high) in BOUNDS.items():
        specs[key] = dict(specs[key], low=low, high=high)
    specs["trained"] = dict(
        specs["trained"], name="Training coverage on active systems"
    )
    specs["change_health"] = dict(
        specs["change_health"], name="Change capacity and workload"
    )
    return dict(block, kpis=specs)


def opening(firm):
    return round(sum(firm.start_demand_by_segment.values()) * 1000)


# Additional planning signals in the enterprise exercise only. Preserve the
# calibrated response limit and do not use any information from future orders.
PLANNING = (
    ("demand_forecasting", .25), ("sales_pipeline", .12),
    ("reporting_olap", .08), ("visual_analytics", .06),
    ("dss_decision_support", .08), ("data_store", .08),
    ("nosql_store", .04), ("master_data_mgmt", .05),
)


def next_plan(prior, orders, caps, t, *, enterprise=False):
    # Fixed-point volume. More planning support gives more weight to recent orders.
    signal = min(
        1.0,
        sum(
            caps.get(k, 0) * w
            for k, w in (
                ("budgeting_planning", 0.35),
                ("mrp_planning", 0.25),
                ("data_integration", 0.20),
                ("knowledge_mgmt", 0.10),
                ("enterprise_collaboration", 0.10),
            ) + (PLANNING if enterprise else ())
        ),
    )
    responsiveness = round(0.45 + 0.5 * signal, 6)
    return dict(
        period=t + 1,
        forecast_milli=round(prior + (orders - prior) * responsiveness),
        recent_weight=responsiveness,
    )


def commitment(firm, history, t, *, enterprise=False, joint=False):
    if len(history) != t - periods.start(history, t):
        raise DecisionError("Incomplete forecast history")
    forecast = opening(firm)
    first = periods.start(history, t)
    for period, r in enumerate(history, first):
        if (
            r["round"] != period
            or r["firm"] != firm.key
            or r["ops"]["forecast"] != forecast / 1000
        ):
            raise DecisionError("Wrong company or forecast period")
        plan = next_plan(
            forecast, r["payables"]["sales"]["ordered_milli"], r["capabilities"], period,
            enterprise=enterprise,
        )
        if joint and period > 0:
            from .joint_planning import seasonal
            plan = seasonal(plan, history[:period-first], r["operating_value"]["planning"], r["payables"])
        if r.get("outlook") != plan:
            raise DecisionError("Closed demand plan does not reconcile")
        forecast = plan["forecast_milli"]
    return forecast


def calculate(pack, firm, history, units, payables, caps, t, *, planning=None):
    from . import observations, people_measures

    if (
        pack.get(operations.SETTING) not in operations.MEASURED_PROFILES
        or payables["period"] != t
    ):
        raise DecisionError("Incorrect measurement period or scoring profile")
    enterprise = pack.get("enterprise_catalogue", False)
    forecast = commitment(firm, history, t, enterprise=enterprise, joint=pack.get(operations.PLANNING, False))
    orders = payables["sales"]["ordered_milli"]
    if orders != sum(
        row["ordered_milli"] for row in payables["sales"]["rows"] if row["origin"] == t
    ):
        raise DecisionError("Unreconciled new orders")
    plan = next_plan(forecast, orders, caps, t, enterprise=enterprise)
    if pack.get(operations.PLANNING) and t > 0:
        from .joint_planning import seasonal
        plan = seasonal(plan, history, planning, payables)
    n, d = min(forecast, orders), max(forecast, orders)
    previous = history[-1]["kpis"]["forecast_accuracy"] if history else 0.85
    detail = {
        "Quarter": t,
        "Forecast units": forecast / 1000,
        "New order units": orders / 1000,
        "Actual minus forecast": (orders - forecast) / 1000,
    }
    if t < pack["meta"]["rounds"]:
        detail.update(
            {
                "Next quarter forecast": plan["forecast_milli"] / 1000,
                "Recent order weight (%)": round(plan["recent_weight"] * 100, 4),
            }
        )
    if "seasonal_share" in plan and t < pack["meta"]["rounds"]:
        detail["Base forecast units"] = plan["base_milli"] / 1000
        detail["Same quarter last year"] = plan["seasonal_milli"] / 1000
        if "adjusted_milli" in plan:
            detail["Seasonal change forecast units"] = plan["adjusted_milli"] / 1000
            detail["Quarters compared"] = plan["samples"]
            detail["Base absolute error units"] = plan["base_error"] / 1000
            detail["Seasonal absolute error units"] = plan["seasonal_error"] / 1000
        detail["Seasonal share (%)"] = round(plan["seasonal_share"] * 100, 4)
        detail["Recent order weight (%)"] = round(plan["recent_weight"] * (1 - plan["seasonal_share"]) * 100, 4)
    result = dict(
        forecast_accuracy=dict(
            value=n / d if d else previous,
            numerator=n / 1000,
            denominator=d / 1000,
            status=(
                "Opening demand plan" if t == 1 else f"Forecast fixed in quarter {t-1}"
            )
            if d
            else "No forecast or orders. Prior accuracy retained.",
            details=[detail],
        )
    )
    result.update(people_measures.observe(pack, firm, units, payables, t))
    if pack[operations.SETTING] == operations.CONTROL_PROFILE:
        from . import invoice_controls
        previous = history[-1]["kpis"]["ap_match"] if history else 0.5
        result["ap_match"] = invoice_controls.observe(payables, previous, history)
    result.update(observations.observe(history, payables, t))
    if result.keys() != LABELS.keys():
        raise DecisionError("Missing operating measure")
    for key, item in result.items():
        if not isfinite(item["value"]) or not 0 <= item["value"] <= 1:
            raise DecisionError(f"Invalid operating result for {key}")
    return result, plan
