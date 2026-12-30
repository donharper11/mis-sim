"""Quarterly work pools. Case times are minutes per aggregate transaction or unit."""

from collections import defaultdict

# Payroll group and quarterly hours assigned per regular seat. Other hours
# remain with the rest of the business, including the separate AP queue.
POOLS = {
    "Sales": ("sales_marketing", 15),
    "Purchasing": ("procurement", 22),
    "Warehouse": ("outbound_logistics", 30),
    "Finance": ("finance", 7),
    "HR": ("human_resources", 40),
    "Management": ("operations", 3),
}
CONTRACT = 40 * 60
QUARTER = 480 * 60
EMPLOYER = 8


def base_wage(package):
    """Split a loaded quarterly package into wages and employer tax, in cents."""
    divisor = 100 + EMPLOYER
    return (package * 100 + divisor // 2) // divisor


def delay(previous):
    """Unfinished order and warehouse reviews delay the next quarter's release."""
    return sum(
        previous.get(k, {}).get("closing_minutes", 0) >= 480
        for k in ("Sales", "Warehouse")
    )


def workload(p, caps, staff, replacements):
    sales = p["sales"]
    receipts = p["rows"]
    orders = sales["rows"]
    exceptions = sum(bool(x["issue"]) for x in receipts)
    mismatches = sum(x["received"] != x["warehouse_milli"] for x in receipts)
    blocked = sum(bool(x["open_milli"] or x["cancelled_milli"]) for x in orders)
    invoices = len(sales["invoices"])
    collections = len(sales["collections"])

    # AP approval time stays in the existing invoice task ledger.
    def strength(*keys):
        return max(caps.get(k, 0) for k in keys)

    return {
        "Sales": (
            round(sales["ordered_milli"] * 180 / 1000) + 60 * len(orders),
            blocked,
            strength("sales_pipeline", "customer_360", "customer_portal"),
        ),
        "Purchasing": (
            480 * len(receipts),
            exceptions,
            strength("supplier_collaboration", "mrp_planning", "supplier_visibility"),
        ),
        "Warehouse": (
            round(sales["shipped_milli"] * 210 / 1000) + 60 * len(receipts),
            mismatches,
            strength("inventory_tracking", "transport_management", "ai_vision_quality"),
        ),
        "Finance": (
            420 * invoices + 300 * collections,
            int(sales["overdue_cents"] > 0),
            strength("gl_consolidation", "budgeting_planning"),
        ),
        "HR": (30 * staff + 1560 * replacements, 0, strength("hr_core", "recruiting")),
        "Management": (
            150 * (len(receipts) + len(orders) + invoices + collections),
            exceptions + mismatches,
            strength(
                "visual_analytics",
                "reporting_olap",
                "dss_decision_support",
                "demand_forecasting",
            ),
        ),
    }


def calculate(t, p, caps, seats, events, previous):
    """Allocate older work first. Unfinished effort retains its original estimate."""
    members = defaultdict(list)
    for uid, dept, role, package in seats:
        if role == "regular":
            members[dept].append((uid, package))
    replacements = sum(event == "Replacement" for *_, event in events)
    work = workload(p, caps, sum(map(len, members.values())), replacements)
    result = {}
    premiums = {}
    for name, (dept, hours) in POOLS.items():
        pool = members[dept]
        if not pool:
            raise ValueError(f"Missing regular payroll group for {name}")
        capacity = len(pool) * hours * 60
        routine, exceptions, specialist = work[name]
        # Two hours for a follow-up, distinct from AP work. Sources can
        # assist only their own portion of a task and never reduce carried work.
        manual = routine + 120 * exceptions
        process = round(
            routine * (0.35 * specialist + 0.10 * caps.get("process_automation", 0))
        )
        lookup = round(manual * 0.12 * caps.get("knowledge_mgmt", 0))
        handoff = round(manual * 0.13 * caps.get("enterprise_collaboration", 0))
        saved = process + lookup + handoff
        incoming = manual - saved
        opening = previous.get(name, {}).get("closing_minutes", 0)
        contractors = min(2, opening // CONTRACT)
        needed = opening + incoming
        extra = max(0, needed - capacity - contractors * CONTRACT)
        overtime = min(extra, capacity // 5)
        closing = extra - overtime
        # Use loaded cost for agency cover and wage-only overtime, consistent
        # with the existing employer tax treatment of AP overtime.
        wage = sum(base_wage(pkg) for _, pkg in pool)
        cost = round(overtime * 1.5 * wage / (len(pool) * QUARTER))
        agency = round(
            contractors
            * CONTRACT
            * 1.25
            * sum(pkg for _, pkg in pool)
            / (len(pool) * QUARTER)
        )
        for i, (uid, _) in enumerate(sorted(pool)):
            premiums[uid] = cost // len(pool) + int(i < cost % len(pool))
        result[name] = dict(
            period=t,
            department=name,
            regular_seats=len(pool),
            exceptions=exceptions,
            manual_minutes=manual,
            process_saved_minutes=process,
            lookup_saved_minutes=lookup,
            handoff_saved_minutes=handoff,
            saved_minutes=saved,
            opening_minutes=opening,
            new_minutes=incoming,
            capacity_minutes=capacity,
            temporary_staff=contractors,
            temporary_minutes=contractors * CONTRACT,
            overtime_minutes=overtime,
            completed_minutes=needed - closing,
            closing_minutes=closing,
            overtime_cents=cost,
            temporary_cents=agency,
        )
    return result, premiums
