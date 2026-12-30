"""Read-only W8 measures from a single committed close. Money is USD cents."""

from .invoice_register import SCALE


def ratio(value, base):
    return value / base if base else None


def observe(r):
    p = r["payables"]
    c, w, credit = p["controls"], p["workforce"], p["credit"]
    events = r["implementations"]["events"]
    minutes = sum(e["minutes"] for e in events)
    fees = sum(e["fee_cents"] for e in events)

    def paid(category):
        return -round(
            SCALE
            * sum(
                e["cash_effect"]
                for e in r["ledger_entries"]
                if e["category"] == category
            )
        )

    if fees != paid("implementation"):
        raise ValueError("Implementation fees do not match posted cash")
    volume = len(p["rows"])
    units = r["units"].values()
    sales = p["sales"]
    training = r["implementations"].get("training", {}).values()
    impact = {}
    if "operating_value" in r:
        effects = r["operating_value"]
        reminded = set(sales["reminded"])
        impact = dict(
            customer_experience=effects["experience"],
            reliable=effects["reliable"],
            recovered_share=effects["recovered"],
            nps=r["kpis"]["nps"],
            churn=r["kpis"]["churn"],
            on_time=r["kpis"]["on_time"],
            returned_milli=sales["returned_milli"],
            verified_receipts=effects["verified_receipts"],
            recruitment_cents=r["administration"]["overhead"]["recruitment"],
            exits=r["administration"]["vacancies"],
            recruiting_saved_cents=effects["recruitment_saved_cents"],
            early_count=len(reminded),
            ar_overdue_cents=sales["overdue_cents"],
            early_cents=sum(
                x["amount_cents"]
                for x in sales["collections"]
                if x["invoice_id"] in reminded
            ),
            uptime=r["kpis"]["uptime"],
            downtime_cents=r["administration"]["charges"]["downtime"],
        )
    if queues := r.get("administration", {}).get("department_work"):
        from .department_work import delay

        impact.update(department_work=queues, release_delay=delay(queues))
    if "economics" in r:
        quote = r["economics"]
        income = r["income_statement"]
        impact.update(
            contract_cents=effects["contract_cents"],
            retired_savings_cents=effects["retired_savings_cents"],
            margin_target=quote["margin"],
            target_price_cents=round(quote["target"] * SCALE)
            if quote["target"] is not None
            else None,
            actual_quote_cents=round(r["price"] * SCALE),
            depreciation_cents=round(income["depreciation"] * SCALE),
            equipment_cents=paid("capex_payment"),
            change_cents=round(income["change_expense"] * SCALE),
            gross_profit_cents=round(
                (
                    income["revenue"]
                    - income["materials_cogs"]
                    - income["fixed_conversion"]
                )
                * SCALE
            ),
            free_cash_cents=round(
                (r["cash_flow"]["cfo"] + r["cash_flow"]["cfi"]) * SCALE
            ),
        )
    return dict(
        **impact,
        round=r["round"],
        project_minutes=minutes,
        project_cents=fees,
        migration_cents=paid("ap_migration"),
        training_cents=paid("training_existing"),
        it_opex_cents=paid("it_opex"),
        finance_minutes=w["project_minutes"],
        overtime_cents=w["overtime_cents"],
        support_coverage=r["support_ratio"],
        trained=r["kpis"]["trained"],
        **r.get("training_summary", {}),
        seat_coverage=ratio(
            sum(x["share"] * x["seats"] for x in training),
            sum(x["seats"] for x in training),
        ),
        ap_score=c["score"],
        support_hours=r["support_hours"],
        required_hours=r["support_need"],
        adoption=ratio(
            sum(u["users"] * u["adoption"] for u in units),
            sum(u["users"] for u in units),
        ),
        mapping_errors=sum(e.get("issues", 0) for e in events if e["action"] == "test"),
        invoices=volume,
        matched=p["matched"],
        wrong=c["incorrect"],
        reversed=c["reversed"],
        retry_minutes=w["retry_minutes"],
        minutes_per_completion=ratio(w["processing_minutes"], w["completed_count"]),
        completed=w["completed_count"],
        backlog=w["backlog_count"],
        overdue_cents=credit["late_cents"],
        paid_share=ratio(p["settled"], p["settled"] + credit["late_cents"]),
        interrupted=sum(bool(x["interruption"]) for x in p["rows"]),
        dispatch_connected=sales["connected"],
        saved_minutes=p["people"]["saved_minutes"],
        fill=ratio(
            sales["shipped_milli"], sales["ordered_milli"] + sales["opening_milli"]
        ),
        outstanding_cents=sales["closing_cents"],
        shortage_milli=p["stock"]["short_milli"],
        operating_profit_cents=round(SCALE * r["income_statement"]["operating_profit"]),
        net_income_cents=round(SCALE * r["income_statement"]["net_income"]),
        **r["perspectives"],
        score=r["firm_score"],
    )
