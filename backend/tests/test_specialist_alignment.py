"""Score evidence for specialist work and connection interruptions."""

import json

import pytest

from app.transformation.competition_present import _alignment_details
from scripts.w16_customers import competition, decisions, opening


@pytest.mark.parametrize("customers", [False, True])
def test_specialist_alignment_uses_closed_processes(customers):
    section = competition.section_from_state(
        *json.loads(opening(True, True, True, True, True, True, customers))
    )
    labels = {
        "customer_supplier_intimacy": "Customer and Supplier Intimacy",
        "operational_excellence": "Operational Excellence",
    }
    for t in range(1, 9):
        records = competition.run_round(section, {
            str(i): decisions("crm" if i % 2 else "mes", 2 if i % 2 else 0, t, "full")
            for i in range(1, 7)
        })
        if t not in (5, 8):
            continue
        for team, product, metric in (
            ("1", "salesforce", "cases"), ("2", "siemens_mes", "changeovers")
        ):
            record = records[team]
            meta = record["option_meta"][product]
            details = _alignment_details(record, product, meta, labels)
            assert details["objective"] == labels[record["objectives"][0]]
            assert details["gains"] == {}
            if t == 5:
                assert not details["blocked"]
                assert details["process"][metric] > 0
                assert details["process"]["minutes"] > 0
                if metric == "cases" and customers:
                    assert 0 <= details["process"]["agreement_cases"] <= details["process"]["cases"]
            else:
                assert details["blocked"] == "delayed"
                assert all(value == 0 for value in details["process"].values())
