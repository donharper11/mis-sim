"""Read-only handover from the case and the original roster, before any decisions."""

from . import competition, invoice_register


def tables(content, specs, team_id):
    section = competition.new_section(content["competition"], specs)
    firm = next(t for t in section.teams if t.key == str(team_id))
    pack = section.pack
    book = firm.register
    result = []

    def add(key, label, rows):
        if rows:
            result.append(
                dict(
                    key=key,
                    label=label,
                    columns=list(rows[0]),
                    rows=rows,
                    row_count=len(rows),
                )
            )

    add(
        "systems",
        "Inherited systems",
        [
            dict(
                name=a["name"],
                category=a["category"],
                vendor=a.get("vendor"),
                purpose=a.get("used_for"),
                condition=a.get("rating"),
            )
            for a in content["baseline"]["assets"]
        ],
    )
    add(
        "departments",
        "Business units",
        [
            dict(department=u["name"], users=u["users"])
            for u in pack["unit_groups"].values()
        ],
    )
    add(
        "quality",
        "Data quality concerns",
        [
            dict(
                record=content["display"]["entities"][key]["name"],
                symptom=content["display"]["entities"][key]["symptom"],
            )
            for key in content["data"]["entities"]
        ],
    )
    add(
        "vendors",
        "Supplier register",
        [
            dict(
                supplier_code=s["code"],
                legacy_code=s["alias"],
                name=s["name"],
                currency=s["currency"],
                terms=s["terms"],
            )
            for s in book["suppliers"]
        ],
    )
    add("materials", "Material register", [dict(book["material"])])
    add(
        "markets",
        "Opening market position",
        [
            dict(
                segment=s["name"],
                market_share=firm.start_shares[s["key"]],
                demand_milli=round(1000 * firm.start_demand_by_segment[s["key"]]),
            )
            for s in pack["segments"]
        ],
    )
    # The dashboard's no-decision scenario is a comparator. Its closing
    # receivables, inventory and supplier liabilities never enter this ledger.
    add(
        "opening_accounts",
        "Opening ledger",
        [
            dict(
                account=k.replace("_", " ").capitalize(),
                amount_cents=round(v * invoice_register.SCALE),
            )
            for k, v in firm.ledger.balance_sheet().items()
            if k != "balanced"
        ],
    )
    for key, label in (
        ("income_statement", "Income statement"),
        ("balance_sheet", "Balance sheet"),
        ("cash_flow", "Cash flow"),
    ):
        add(
            "benchmark_" + key,
            "Benchmark · " + label,
            [
                dict(
                    line={
                        "cfo": "Operating cash flow",
                        "cfi": "Investing cash flow",
                        "cff": "Financing cash flow",
                    }.get(k, k.replace("_", " ").capitalize()),
                    amount_cents=round(v * invoice_register.SCALE),
                )
                for k, v in firm.baseline_snapshot[key].items()
                if not isinstance(v, bool)
            ],
        )
    add(
        "benchmark_kpis",
        "Benchmark · Scorecard",
        [
            dict(measure=pack["kpis"][k]["name"], index=v)
            for k, v in firm.baseline_snapshot["kpi_indices"].items()
        ],
    )
    return result
