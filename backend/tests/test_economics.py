"""Verify margin policy and contract retirement against the operating ledger."""

from copy import deepcopy
from pathlib import Path

import pytest
from test_ap_migration import reload, step
from test_module_implementation import plan

from app.simulation.content import load_runtime_pack
from app.transformation import (
    administration,
    company_history,
    economics,
    handover,
    implementation_evidence,
    operations,
    score_evidence,
)
from app.transformation.competition import (
    DecisionError,
    section_from_state,
    section_to_state,
)


@pytest.fixture(scope="module")
def inherited():
    pack = load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    )
    c = operations.configure(
        pack.transformation,
        operations.CONTROL_PROFILE,
        enterprise=True,
        implementation=3,
    )
    state, history = handover.generate(
        c, [dict(key="A", name="Company", strategy="cost_leadership", objectives=[])]
    )
    return section_from_state(dict(c["competition"], legacy_year=True), state, history)


def test_cost_window_and_price_cap(inherited):
    history = deepcopy(inherited.teams[0].records)
    market = inherited.pack["constants"]["market"]
    window = [None, *history]

    def estimate():
        return economics.quote(window, 0.02, 0.1, 1, market)

    initial = estimate()
    assert initial["units"] > 0
    assert initial["target"] == pytest.approx(
        initial["costs"] / initial["units"] / 0.98
    )
    history[-1]["income_statement"]["change_expense"] += 500
    assert estimate() == initial
    history[-1]["income_statement"]["depreciation"] += 500
    assert estimate()["floor"] == market["price_factor_max"]
    for r in history:
        r["payables"]["sales"]["shipped_milli"] = r["payables"]["sales"][
            "returned_milli"
        ]
    assert estimate()["target"] is None
    assert estimate()["floor"] == market["price_factor_min"]


def test_new_rules_pinned(inherited):
    with pytest.raises(DecisionError, match="operating value"):
        section_from_state(
            dict(inherited.pack, module_implementation=2), section_to_state(inherited)
        )
    s = reload(inherited)
    step(s)
    firm = s.teams[0]
    history = [(x["round"], x) for x in firm.records]
    score_evidence.audit(s, firm, history)
    history[-1][1]["economics"]["target"] += 0.01
    with pytest.raises(ValueError, match="target price"):
        score_evidence.audit(s, firm, history)


def test_contract_savings_require_retirement(inherited):
    s = reload(inherited)
    step(s, [dict(buy="salesforce")])
    step(s)
    step(s, [plan("orders", "salesforce", "test")])
    deployed = step(s, [plan("orders", "salesforce", "deploy")])
    assert deployed["operating_value"]["retired_savings_cents"] == 0
    for action in ("rollback", None):
        control = step(reload(s), [plan("orders", "legacy", action)] if action else [])
        assert implementation_evidence.observe(control)["retired_savings_cents"] == 0
    r = step(s, [plan("orders", "legacy", "retire")])
    result = implementation_evidence.observe(r)
    saving = result["retired_savings_cents"]
    assert saving == result["contract_cents"] > 0
    assert (
        control["administration"]["overhead"]["office_services"]
        - r["administration"]["overhead"]["office_services"]
        == saving
    )
    s = reload(s)
    assert step(s)["operating_value"]["retired_savings_cents"] == saving
    records = s.teams[0].records
    company_history.project(records, "A")
    records[-1]["operating_value"]["retired_savings_cents"] += 1
    with pytest.raises(ValueError, match="legacy service"):
        administration.tables(records, "A")
