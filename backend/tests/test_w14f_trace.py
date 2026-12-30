"""Regression for application attribution in a multi-firm close."""

import json

import pytest

from app.transformation import competition
from scripts.w11_pilot import command
from scripts.w14_diagnostics import opening


def test_yield_credit_belongs_only_to_firm_using_mes():
    section = competition.section_from_state(
        *json.loads(opening(market_rules=True, erp_sharing=True))
    )
    competition.run_round(section, {"1": [dict(buy="siemens_mes")]})
    competition.run_round(section, {})
    competition.run_round(section, {"1": [command("service", "siemens_mes")]})
    records = competition.run_round(section, {})
    plant = records["1"]
    caps = plant["capabilities"]
    expected = 0.08 * (0.45 * caps["production_execution"] + 0.35 * caps["quality_spc"])
    assert expected > 0
    assert sum(plant["kpi_contributions"]["yield"].values()) == pytest.approx(expected)
    ledger = plant["value_ledger"]["siemens_mes"]
    assert ledger["kpi_contributions"]["yield"] == pytest.approx(expected)
    for key, record in records.items():
        if key != "1":
            assert record["kpi_contributions"] is not plant["kpi_contributions"]
            assert not sum(record["kpi_contributions"]["yield"].values())
