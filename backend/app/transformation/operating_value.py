"""Enterprise v2 case assumptions. Effects use realized capability after adoption."""


def enabled(pack, t):
    return pack.get("module_implementation") in (2, 3, 4) and t > 0


def experience(previous, caps):
    """One quarter of evidence before customers can react. A remedy never unships a return."""
    s = previous["payables"]["sales"]
    due = s["opening_milli"] + s["ordered_milli"]
    on_time = previous["kpis"]["on_time"]
    good = s["shipped_milli"] - s["returned_milli"]
    # Estimate overlap of damage, non-delivery and late arrivals. Empty market is neutral.
    reliable = on_time * good / due if due else 0.8
    handling = min(
        1,
        0.5 * caps.get("service_case_mgmt", 0)
        + 0.3 * caps.get("customer_360", 0)
        + 0.2 * caps.get("customer_portal", 0),
    )
    recovered = (1 - reliable) * handling if due else 0
    return dict(reliable=reliable, recovered=recovered, experience=reliable + recovered)


def work(caps):
    """Fraction of dispatches scheduled, balances followed up and vacancies assisted."""
    return dict(
        routing=min(
            1,
            caps.get("transport_management", 0)
            + 0.5 * caps.get("inventory_tracking", 0),
        ),
        reminders=min(
            1, caps.get("gl_consolidation", 0) + 0.5 * caps.get("budgeting_planning", 0)
        ),
        recruiting=min(1, caps.get("recruiting", 0) + 0.5 * caps.get("hr_core", 0)),
        learning=min(1, caps.get("learning_mgmt", 0) + 0.5 * caps.get("hr_core", 0)),
    )
