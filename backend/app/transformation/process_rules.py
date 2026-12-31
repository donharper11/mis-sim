"""W15. Quarterly decisions based only on closed orders and opening availability."""

from . import strategic_alignment, training_audience

CRM = ("salesforce", "hubspot")
MES = "siemens_mes"
INTIMACY = "customer_supplier_intimacy"
CASE_MINUTES = 60
WINDOW_MINUTES = 120  # per trained, active representative before quotes close
SHIFT_MINUTES = 60 * 8 * 65
SETUP_MINUTES = 90


def readiness(firm, delivery, units, product, department, strategy, objective):
    unit = units[department]
    option = firm.options.get(product)
    reason = None
    if not option or option.live_age(delivery.t) is None:
        reason = "Awaiting deployment"
    elif firm.strategy != strategy or objective not in firm.objectives:
        reason = "Outside the current strategy or objectives"
    elif delivery.t <= max(
        firm.strategy_disruption_until, firm.objective_disruption_until
    ):
        reason = "Strategy transition"
    elif delivery.modules["books"]["inventory"]["owner"] == "legacy":
        reason = "Inventory still uses a spreadsheet"
    elif "integration" not in delivery.modules["services"]:
        reason = "No inventory connection"
    else:
        reason = strategic_alignment.interruption(
            product, delivery
        ) or delivery.link_issue(0)
    if reason:
        return dict(blocked=reason, active=0, redesign=0, rights=0)
    trained = training_audience.effective_share(option, firm.train_existing_targets)
    active = min(unit["adoption"], option.licences) * trained
    if not active:
        reason = "No trained users working in the system"
    elif not option.redesign or not option.rights:
        reason = "Process redesign and decision rights required"
    return dict(
        blocked=reason,
        active=active,
        redesign=option.redesign / 100,
        rights=option.rights / 100,
    )


def renewals(
    lines,
    prior_t,
    assessed_shipments,
    handling,
    ready,
    users,
    pending=(),
    *,
    cohort=False,
):
    """Only new orders enter once. Late work is estimated, never retrospectively shipped."""
    queue = []
    for line in [*pending, *(r for r in lines if r["origin"] == prior_t)]:
        if not line["ordered_milli"]:
            continue
        # An order joins the renewal cohort once. Pending shipments have no
        # adverse signal yet. Unfilled volume remains exposed even without a dispatch.
        status = assessed_shipments.get(line["shipment_id"])
        if line["shipment_id"] and not status:
            continue
        on_time = float(status != "Late")
        ordered = line["ordered_milli"]
        good = line["shipped_milli"] - line["returned_milli"]
        exposed = ordered - line["shipped_milli"]
        # A service remedy can address late or damaged shipments, never missing goods.
        actionable = (
            (line["shipped_milli"] - good * on_time) * (1 - handling) if status else 0
        )
        queue.append(
            dict(
                order=line["order_id"],
                status=status or "Unshipped",
                customer=line["customer"],
                segment=line["segment"],
                ordered=ordered,
                exposed=exposed + actionable,
                actionable=actionable,
                **(
                    dict(
                        handled=(line["shipped_milli"] - good * on_time) * handling
                        if status
                        else 0
                    )
                    if cohort
                    else {}
                ),
                value=actionable * line["price_cents"] / 1000,
            )
        )
    queue.sort(key=lambda x: (-x["value"], x["order"]))
    minutes = (
        0
        if ready["blocked"]
        else int(users * ready["active"] * WINDOW_MINUTES * ready["redesign"])
    )
    used = 0
    segments = {}
    for row in queue:
        worked = row["actionable"] > 0 and used + CASE_MINUTES <= minutes
        used += CASE_MINUTES if worked else 0
        row["resolved"] = row["actionable"] * ready["rights"] if worked else 0
        segment = segments.setdefault(
            row["segment"], dict(ordered=0, exposed=0, resolved=0)
        )
        for k in segment:
            segment[k] += row[k]
    for seg in segments.values():
        seg["release"] = attrition(seg["ordered"], seg["exposed"] - seg["resolved"])
    return dict(**ready, minutes=minutes, used=used, queue=queue, segments=segments)


def attrition(total, unresolved):
    # A floor of 2% plus one in five unresolved order equivalents re-shop.
    return min(0.12, 0.02 + 0.20 * max(0, unresolved) / total) if total else 0


def schedule(lines, prior_t, ready):
    """Use last quarter's order mix as the planning template, one family per segment."""
    jobs = [r for r in lines if r["origin"] == prior_t and r["ordered_milli"]]

    def switches(rows):
        return sum(a["segment"] != b["segment"] for a, b in zip(rows, rows[1:]))

    before = switches(jobs)
    # A dispatcher can move jobs only in the authorized portion of the sequence.
    n = (
        0
        if ready["blocked"]
        else round(
            len(jobs)
            * min(1, ready["active"] * 2)
            * min(ready["rights"], ready["redesign"])
        )
    )
    scheduled = sorted(jobs[:n], key=lambda r: r["segment"]) + jobs[n:]
    if switches(scheduled) >= before:
        scheduled = jobs
    after = switches(scheduled)
    saved = min(SHIFT_MINUTES, (before - after) * SETUP_MINUTES)
    return dict(
        **ready,
        before=before,
        after=after,
        saved_minutes=saved,
        sequence=[r["order_id"] for r in scheduled],
        capacity_gain=saved / SHIFT_MINUTES,
        scrap_recovery=0.5 * (before - after) / max(1, before),
    )


def plan(firm, delivery, units, caps, *, cohort=False):
    last = firm.records[-1]
    lines = last["payables"]["sales"]["rows"]
    state = delivery.modules
    owner = state["books"]["orders"]["owner"]
    crm = owner if owner in CRM else None
    mes = MES if MES in state["services"] else None
    service = readiness(firm, delivery, units, crm, "service", INTIMACY, INTIMACY)
    plant = readiness(
        firm,
        delivery,
        units,
        mes,
        "operations",
        "cost_leadership",
        "operational_excellence",
    )
    handling = min(
        1,
        0.5 * caps.get("service_case_mgmt", 0)
        + 0.3 * caps.get("customer_360", 0)
        + 0.2 * caps.get("customer_portal", 0),
    )
    assessed_shipments = last.get("processes", {}).get("assessed")
    if assessed_shipments is None:
        from .observations import observe

        assessed_shipments = assessed(
            observe(firm.records[:-1], last["payables"], last["round"])["on_time"][
                "details"
            ]
        )
    pending = []
    if len(firm.records) > 1:
        older = firm.records[-2]
        pending = [
            r
            for r in older["payables"]["sales"]["rows"]
            if r["origin"] == older["round"] and r["shipment_id"] in assessed_shipments
        ]
    return dict(
        renewals=renewals(
            lines,
            last["round"],
            assessed_shipments,
            handling,
            service,
            units["service"]["users"],
            pending,
            cohort=cohort,
        ),
        schedule=schedule(lines, last["round"], plant),
    )


def churn(plan, default):
    rows = plan["renewals"]["segments"].values()
    total = sum(r["ordered"] for r in rows)
    return sum(r["release"] * r["ordered"] for r in rows) / total if total else default


def clear(segment, inertia, previous, choices, firmware):
    """Return the re-contested portion of repeat demand to the same finite market."""
    released = {}
    for key, share in previous.items():
        process = firmware.get(key, {}).get("processes")
        cohort = process["renewals"]["segments"].get(segment) if process else None
        fraction = cohort["release"] if cohort else 0.02
        released[key] = inertia * share * fraction
    pool = sum(released.values())
    return {key: pool * choices[key] - released[key] for key in previous}


def recover(value, processes, prior):
    sales = prior["payables"]["sales"]
    due = sales["opening_milli"] + sales["ordered_milli"]
    resolved = sum(s["resolved"] for s in processes["renewals"]["segments"].values())
    if due:
        value["recovered"] = min(
            1 - value["reliable"], value["recovered"] + resolved / due
        )
        value["experience"] = value["reliable"] + value["recovered"]


def dispatch_days(schedule, capacity, production, uptime_capacity):
    """Whole shifts of spare time can accelerate dispatch, never before intake."""
    if not uptime_capacity or not schedule["saved_minutes"]:
        return 0
    used = min(capacity, max(0, production - uptime_capacity))
    spare = max(0, schedule["saved_minutes"] - used * SHIFT_MINUTES / uptime_capacity)
    return min(2, int(spare // 480))


def assessed(details):
    """Only shipments with a closed promise are eligible for service follow-up."""
    return {row["Shipment"]: row["Status"] for row in details if row["Eligible units"]}
