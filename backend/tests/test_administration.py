"""Activity must explain actual corporate cash charges across a restart."""

import json
from copy import deepcopy

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import administration, competition, handover, operations
from test_ap_migration import reload, step
from test_operations_pilot import PACK


@pytest.fixture(scope="module")
def company():
    content = operations.configure(
        load_runtime_pack(PACK).transformation, operations.CONTROL_PROFILE
    )
    specs = [dict(key="A", name="A", strategy="cost_leadership")]
    state, records = json.loads(json.dumps(handover.generate(content, specs)))
    section = competition.section_from_state(
        dict(content["competition"], legacy_year=True), state, records
    )
    step(
        section,
        [dict(hire="support", n=2), dict(ap_staff="support"), dict(stock_count="count")],
    )
    section = reload(section)
    step(section, [dict(ap_staff="standard"), dict(collections="followup")])
    return section.teams[0].records


def test_statements_and_staff(company):
    data = {x["key"]: x["rows"] for x in administration.tables(company, "A")}
    hires = {e["employee_id"] for e in data["staff_events"] if e["event"] == "IT hire"}
    assert len(hires) == 2
    for r in company:
        t = r["round"]

        def rows(key):
            return [x for x in data[key] if x["period"] == t]

        pays = rows("payroll")
        it = [x for x in pays if x["employee_id"] in hires]
        assert len(it) == (2 if t > 0 else 0)
        assert all(x["cost_cents"] == 2_000_000 for x in it)
        assert len(pays) == 273 + len(it)
        assert len({p["employee_id"] for p in pays}) == len(pays)
        assert len({p["paid_on"] for p in pays}) == 1
        assert all(
            x["gross_cents"] == x["withheld_cents"] + x["net_pay_cents"] for x in pays
        )
        taxes = {x["category"]: x["paid_cents"] for x in rows("taxes")}
        statement = r["income_statement"]
        assert taxes["Employee withholding"] == sum(p["withheld_cents"] for p in pays)
        assert taxes["Employer payroll tax"] == sum(
            p["employer_tax_cents"] for p in pays
        )
        assert taxes["Corporate income tax"] == round(
            max(statement["pretax_income"], 0) * 0.20 * 10**8
        )
        assert sum(row["amount_cents"] for row in rows("overhead")) == round(
            statement["unit_run_cost"] * 10**8
        )
        assert sum(row["amount_cents"] for row in rows("facilities")) == round(
            statement["fixed_conversion"] * 10**8
        )
        assert r["balance_sheet"]["balanced"]
        if t > -3:
            left = {
                x["employee_id"]
                for x in data["staff_events"]
                if x["event"] == "Departure" and x["period"] == t - 1
            }
            assert left and left.isdisjoint(p["employee_id"] for p in pays)
    assert any(
        x["period"] == 1 and x["category"] == "ap_staff" and x["amount_cents"] == 80000
        for x in data["overhead"]
    )


@pytest.mark.parametrize("defect", ["net", "identity", "plant", "tax", "duplicate"])
def test_reject_inconsistent_records(company, defect):
    records = deepcopy(company)
    doc = records[-1]["administration"]
    if defect == "net":
        doc["payroll"][0][7] += 1
    elif defect == "identity":
        doc["payroll"][0][0] = "E-B-0001"
    elif defect == "plant":
        doc["meter_open"] += 1
    elif defect == "tax":
        records[-1]["income_statement"]["tax_expense"] += 0.01
    else:
        doc["payroll"].append(doc["payroll"][0])
    with pytest.raises(ValueError):
        administration.tables(records, "A")
