"""Quarterly personnel, payroll, plant and tax subledgers for the operating year.

All money below is integer USD cents. Model tax assumptions are course rules.
The legacy firm-level conversion and unit-run estimates are replaced at posting.
"""

from datetime import date, timedelta
from hashlib import blake2b

from . import periods, department_work
from .invoice_register import SCALE, day

WITHHOLDING = 15
EMPLOYER = department_work.EMPLOYER
# Standard loaded cost per seat varies by function. The weighted total is
# anchored to 70% of the case's original unit-run budget.
WEIGHTS = {"technology": 135, "finance": 110, "operations": 95, "service": 90}
LABELS = {
    "employees": "Employee register",
    "staff_events": "Hiring and departures",
    "staffing": "Headcount and vacancies",
    "payroll": "Payroll and deductions",
    "overhead": "Operating overhead",
    "facilities": "Plant expenses",
    "taxes": "Tax assessments and payments",
}


def initialize(firm):
    firm.register["personnel"] = dict(
        period=periods.FIRST - 1, seats=[], serial=0, fraction=0.0, meter=0
    )


def cents(value):
    return round(value * SCALE)


def post(firm, t, account, category, description, amount):
    if amount < 0:
        raise ValueError("Negative operating charge")
    firm.ledger.post(
        t,
        description,
        [(account, amount / SCALE), ("cash", -amount / SCALE)],
        "operating",
        category,
    )


def close(firm, pack, t, kpis, production, work, value=None, report=None, caps=None):
    state = firm.register["personnel"]
    if state["period"] != t - 1:
        raise ValueError("Wrong personnel opening period")
    plant = pack["constants"]["plant"]
    cm = firm.cost_multiplier
    base = cents(plant["unit_run_base"] * cm)
    groups = pack["unit_groups"]
    prefix = f"{firm.key}-{periods.code(t)}"
    seats = state["seats"]
    events, payroll = [], []
    starting = len(seats)
    counts = {k: v["users"] for k, v in sorted(groups.items())}
    weight = sum(n * WEIGHTS.get(k, 100) for k, n in counts.items())

    def hire(dept, role, reason, package):
        state["serial"] += 1
        uid = f"E-{firm.key}-{state['serial']:05}"
        seats.append([uid, dept, role, package])
        events.append([uid, dept, role, reason])

    for dept, count in counts.items():
        active = sum(d == dept and role == "regular" for _, d, role, _ in seats)
        if active > count or (t == periods.FIRST and active):
            raise ValueError("Invalid department staffing")
        for _ in range(count - active):
            hire(
                dept,
                "regular",
                "Opening staff" if t == periods.FIRST else "Replacement",
                round(base * 0.70 * WEIGHTS.get(dept, 100) / weight),
            )
    for role, count in sorted(firm.hires.items()):
        active = sum(r == role for _, _, r, _ in seats)
        if active > count:
            raise ValueError("IT staffing mismatch")
        for _ in range(count - active):
            hire("technology", role, "IT hire", cents(pack["hires"][role]["cost"]))

    queues = {}
    premiums = {}
    if pack.get("module_implementation") == 4:
        prior = (
            firm.records[-1]["administration"]["department_work"]
            if firm.records
            else {}
        )
        queues, premiums = department_work.calculate(
            t, report, caps, seats, events, prior
        )
    # IT contracts and AP overtime already have separate postings. Attribute
    # overtime to the duty officer and split loaded packages without a second charge.
    duty = next(uid for uid, dept, _, _ in seats if dept == "finance")
    for uid, dept, role, package in seats:
        wage = department_work.base_wage(package)
        overtime = work["overtime_cents"] if uid == duty else 0
        overtime += premiums.get(uid, 0)
        gross = wage + overtime
        withheld = (gross * WITHHOLDING + 50) // 100
        payroll.append(
            [
                uid,
                dept,
                role,
                wage,
                overtime,
                gross,
                withheld,
                gross - withheld,
                package - wage,
                package + overtime,
            ]
        )

    # The turnover model sets expected separations. Carry fractional people
    # between quarters. Vacant seats reopen on the next payroll.
    regular = [uid for uid, _, role, _ in seats if role == "regular"]
    expected = len(regular) * kpis["turnover"] + state["fraction"]
    exits = int(expected)
    state["fraction"] = expected - exits

    def priority(uid):
        return blake2b(f"{prefix}/{uid}".encode(), digest_size=16).digest()

    departing = set(sorted(regular, key=priority)[:exits])
    events.extend(
        [uid, dept, role, "Departure"]
        for uid, dept, role, _ in seats
        if uid in departing
    )
    state["seats"] = [s for s in seats if s[0] not in departing]
    state["period"] = t

    # Replace the old continuous turnover surcharge with actual exit costs.
    # The baseline provision is removed first. Close time drives office effort.
    provision = cents(4.912 * 0.045 * cm)
    deductions = sum(
        (p[3] * WITHHOLDING + 50) // 100 for p in payroll if p[2] == "regular"
    )
    overhead = {
        "salary_paid": sum(p[3] for p in payroll if p[2] == "regular") - deductions,
        "salary_withholding": deductions,
        "payroll_employer": sum(p[8] for p in payroll if p[2] == "regular"),
        "recruitment": exits * round(4.912 * cm * SCALE / len(regular)),
        "office_services": base
        - round(base * 0.70)
        - provision
        + cents(0.015 * (kpis["close_days"] - 12) * cm),
    }
    if value is not None:
        # Up to half of recruitment expense is search and screening work.
        value["recruitment_saved_cents"] = round(
            overhead["recruitment"] * 0.5 * value["recruiting"]
        )
        overhead["recruitment"] -= value["recruitment_saved_cents"]
    if queues:
        overhead["department_overtime"] = sum(premiums.values())
        overhead["temporary_staff"] = sum(x["temporary_cents"] for x in queues.values())
    if pack.get("module_implementation") in (3, 4) and t > 0:
        # Each inherited register reserves 5% of the base outside-services budget.
        # The contract ends only on explicit retirement. AP has its own standby bill.
        books = firm.register["implementations"]["books"]
        rate = round((base - round(base * 0.70) - provision) * 0.05)
        saving = rate * sum("legacy" in b["retired"] for b in books.values())
        value.update(contract_cents=rate, retired_savings_cents=saving)
        overhead["office_services"] -= saving
    if value is not None and "account_service" in value:
        overhead["account_service"] = value["account_service"]
    for category, amount in overhead.items():
        post(
            firm,
            t,
            "unit_run_cost",
            category,
            category.replace("_", " ").capitalize(),
            amount,
        )

    # The base plant contract covers rent, maintenance and reference power.
    # Power varies with physical output. Downtime follows the existing uptime rule.
    fixed = cents(plant["conversion_fixed"] * cm)
    reference = max(1, round(sum(firm.start_demand_by_segment.values()) * 1000))
    opening = state["meter"]
    state["meter"] += round(production * 1000)
    charges = {
        "plant_lease": round(fixed * 0.55),
        "maintenance": round(fixed * 0.25),
        "utilities": round(fixed * 0.20 * (state["meter"] - opening) / reference),
        "downtime": cents(plant["downtime_cost"] * (1 - kpis["uptime"]) * cm),
    }
    for category, amount in charges.items():
        post(
            firm,
            t,
            "fixed_conversion",
            category,
            category.replace("_", " ").capitalize(),
            amount,
        )
    data = dict(
        events=events,
        payroll=payroll,
        **({"department_work": queues} if queues else {}),
        overhead=overhead,
        charges=charges,
        opening=starting,
        closing=len(state["seats"]),
        vacancies=exits,
        meter_open=opening,
        meter_close=state["meter"],
        reference=reference,
        reference_power_cents=fixed * 0.20,
        operating_uptime=kpis["uptime"],
        downtime_rate_cents=plant["downtime_cost"] * cm * SCALE,
        turnover=kpis["turnover"],
        tax_rate=plant["base_net_income_tax_rate"],
    )
    return data, sum(overhead.values()) / SCALE, sum(charges.values()) / SCALE


PAY = (
    "employee_id",
    "department",
    "role",
    "salary_cents",
    "overtime_cents",
    "gross_cents",
    "withheld_cents",
    "net_pay_cents",
    "employer_tax_cents",
    "cost_cents",
)


def tables(records, key):
    """Reconcile each close before exposing named fields to the owning firm."""
    rows = {k: [] for k in LABELS}
    previous = {}
    if records and "department_work" in records[0]["administration"]:
        rows["department_work"] = []
    people = {}
    active = set()
    meter = 0
    for t, r in enumerate(records, periods.FIRST):
        data = r["administration"]
        if r["round"] != t or r["firm"] != key or len(active) != data["opening"]:
            raise ValueError("Broken personnel history")
        prefix = f"{key}-{periods.code(t)}"
        settled = (date.fromisoformat(day(t + 1)) - timedelta(days=1)).isoformat()
        leaving = set()
        for uid, dept, role, event in data["events"]:
            if event == "Departure":
                if (
                    uid not in active
                    or uid in leaving
                    or people[uid]["department"] != dept
                    or people[uid]["role"] != role
                ):
                    raise ValueError("Invalid departure")
                leaving.add(uid)
                people[uid].update(exit_period=t, status="Departed")
            else:
                if (
                    uid in people
                    or not uid.startswith(f"E-{key}-")
                    or event not in ("Opening staff", "Replacement", "IT hire")
                    or (event == "Opening staff") != (t == periods.FIRST)
                ):
                    raise ValueError("Invalid employee identity")
                active.add(uid)
                people[uid] = dict(
                    employee_id=uid,
                    department=dept,
                    role=role,
                    entry_period=None if event == "Opening staff" else t,
                    exit_period=None,
                    status="Active",
                )
            rows["staff_events"].append(
                dict(period=t, employee_id=uid, department=dept, role=role, event=event)
            )
        paid = set()
        for p in data["payroll"]:
            uid, dept, role, wage, extra, gross, held, net, employer, total = p
            if (
                uid not in active
                or uid in paid
                or people[uid]["role"] != role
                or people[uid]["department"] != dept
                or gross != wage + extra
                or gross != held + net
                or held != (gross * WITHHOLDING + 50) // 100
                or wage != department_work.base_wage(total - extra)
                or total != gross + employer
                or min(p[3:]) < 0
            ):
                raise ValueError("Invalid payroll allocation")
            paid.add(uid)
            rows["payroll"].append(
                dict(
                    period=t,
                    paid_on=settled,
                    payslip_id=f"PAYROLL-{periods.code(t)}-{uid}",
                    **dict(zip(PAY, p, strict=True)),
                )
            )
        if paid != active:
            raise ValueError("Missing employee payment")
        active -= leaving
        if len(active) != data["closing"] or len(leaving) != data["vacancies"]:
            raise ValueError("Headcount does not reconcile")
        rows["staffing"].append(
            dict(
                period=t,
                opening=len(paid) if t == periods.FIRST else data["opening"],
                additions=0 if t == periods.FIRST else len(paid) - data["opening"],
                departures=len(leaving),
                closing=len(active),
                vacancies=len(leaving),
                turnover_rate=data["turnover"],
            )
        )

        def check(category, amount, account):
            entries = [e for e in r["ledger_entries"] if e["category"] == category]
            if (
                len(entries) != int(amount != 0)
                or cents(sum(-e["cash_effect"] for e in entries)) != amount
                or cents(sum(v for e in entries for a, v in e["lines"] if a == account))
                != amount
            ):
                raise ValueError("Unreconciled expense " + category)

        if "economics" in r:
            v = r["operating_value"]
            count = sum(
                "legacy" in b["retired"] for b in r["implementations"]["books"].values()
            )
            if v["retired_savings_cents"] != v["contract_cents"] * count:
                raise ValueError("Incorrect legacy service savings")
        payroll = data["payroll"]
        regular = [p for p in payroll if p[2] == "regular"]
        if "department_work" in rows or "department_work" in data:
            seats = [(p[0], p[1], p[2], p[9] - p[4]) for p in payroll]
            expected, extras = department_work.calculate(
                t, r["payables"], r["capabilities"], seats, data["events"], previous
            )
            officer = next(p[0] for p in regular if p[1] == "finance")
            ap = r["payables"]["workforce"]["overtime_cents"]
            if (
                "department_work" not in rows
                or expected != data.get("department_work")
                or sum(extras.values()) != data["overhead"]["department_overtime"]
                or sum(v["temporary_cents"] for v in expected.values())
                != data["overhead"]["temporary_staff"]
                or any(
                    p[4] != extras.get(p[0], 0) + (ap if p[0] == officer else 0)
                    for p in payroll
                )
            ):
                raise ValueError(
                    "Department work differs from transaction or payroll records"
                )
            rows["department_work"].extend(expected.values())
            previous = expected
        work = r["payables"]["workforce"]
        check("hires", sum(p[9] for p in payroll if p[2] != "regular"), "it_opex")
        check("ap_overtime", work["overtime_cents"], "unit_run_cost")
        check("ap_staff", work["staff_cost"], "unit_run_cost")
        if (
            sum(p[3] for p in regular)
            != data["overhead"]["salary_paid"] + data["overhead"]["salary_withholding"]
            or sum((p[3] * WITHHOLDING + 50) // 100 for p in regular)
            != data["overhead"]["salary_withholding"]
            or sum(p[8] for p in regular) != data["overhead"]["payroll_employer"]
            or sum(p[4] for p in payroll)
            != work["overtime_cents"] + data["overhead"].get("department_overtime", 0)
        ):
            raise ValueError("Payroll differs from labor costs")
        for kind, amount in {
            **data["overhead"],
            "ap_staff": work["staff_cost"],
            "ap_overtime": work["overtime_cents"],
            "ar_followup": r["payables"]["sales"]["fee_cents"],
            "stock_count": r["payables"]["stock"]["count_cost"],
        }.items():
            check(kind, amount, "unit_run_cost")
            rows["overhead"].append(
                dict(
                    period=t,
                    charge_id=f"OH-{prefix}-{kind}",
                    category=kind,
                    amount_cents=amount,
                )
            )
        if (
            meter != data["meter_open"]
            or data["charges"]["utilities"]
            != round(
                data["reference_power_cents"]
                * (data["meter_close"] - meter)
                / data["reference"]
            )
            or data["charges"]["downtime"]
            != round(data["downtime_rate_cents"] * (1 - data["operating_uptime"]))
            or data["meter_close"] - meter != round(r["ops"]["production"] * 1000)
            or sum(data["charges"].values()) != cents(r["ops"]["fixed_conversion"])
        ):
            raise ValueError("Plant cost or meter discrepancy")
        meter = data["meter_close"]
        for kind, amount in data["charges"].items():
            check(kind, amount, "fixed_conversion")
            rows["facilities"].append(
                dict(
                    period=t,
                    bill_id=f"PLANT-{prefix}-{kind}",
                    category=kind,
                    production_milli=meter - data["meter_open"]
                    if kind == "utilities"
                    else None,
                    paid_on=settled,
                    uptime=data["operating_uptime"] if kind == "downtime" else None,
                    amount_cents=amount,
                )
            )
        statement = r["income_statement"]
        taxable = max(0, statement["pretax_income"])
        tax = cents(taxable * data["tax_rate"])
        check("tax", tax, "tax_expense")
        if tax != cents(statement["tax_expense"]):
            raise ValueError("Tax does not reconcile")
        for kind, basis, rate, amount in (
            (
                "Employee withholding",
                sum(p[5] for p in payroll),
                WITHHOLDING / 100,
                sum(p[6] for p in payroll),
            ),
            (
                "Employer payroll tax",
                sum(p[3] for p in payroll),
                EMPLOYER / 100,
                sum(p[8] for p in payroll),
            ),
            ("Corporate income tax", cents(taxable), data["tax_rate"], tax),
        ):
            rows["taxes"].append(
                dict(
                    period=t,
                    paid_on=settled,
                    payment_id=f"TAX-{prefix}-{len(rows['taxes'])+1}",
                    category=kind,
                    taxable_cents=basis,
                    rate=rate,
                    paid_cents=amount,
                )
            )
    rows["employees"] = list(people.values())
    return [
        dict(
            key=k,
            label="Department workload" if k == "department_work" else LABELS[k],
            columns=list(items[0]),
            row_count=len(items),
            rows=items,
        )
        for k, items in rows.items()
    ]
