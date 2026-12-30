from pathlib import Path

import pytest

from app.simulation.content import load_runtime_pack
from app.simulation.types import CommandV1
from app.transformation.competition import (
    DecisionError,
    new_section,
    run_round,
    section_from_state,
    section_to_state,
)
from app.transformation import operations
from app.transformation.payables import compare, process


def workload(**overrides):
    args = dict(
        period=4,
        firm="a",
        suppliers={"a": dict(want=600, allocation=600, price_multiplier=1)},
        required=600,
        cost=12.00000001,
        policy="strict",
        quality=0.6,
        caps={"ap_three_way_match": 1, "ai_invoice_matching": 1},
        sources={},
        uptime=1,
    )
    return process(**(args | overrides))


def test_quantity_price_and_control():
    assert compare(100, 100, 100, 10000, 10000) == 100
    assert compare(100, 98, 98, 10000, 10000) == 80
    assert compare(100, 100, 100, 10000, 10150) == 85
    assert compare(100, 98, 100, 10000, 10000) == 60
    strict = workload()
    human = workload(policy="review")
    auto = workload(policy="delegated")
    assert strict == workload()
    assert not human["matched"] and strict["matched"]
    assert sum(r["cleared"] for r in auto["rows"]) > sum(
        r["cleared"] for r in strict["rows"]
    )
    assert any(r["issue"] and r["cleared"] for r in auto["rows"])
    assert all(r["actor"] == "Finance" for r in workload(uptime=0)["rows"])
    assert all(x["settled"] == 1200000001 for x in [strict, human, auto])
    assert strict["minutes"] < human["minutes"]
    assert strict["overtime"] < human["overtime"]


def test_unfilled_partial_flex_and_empty():
    suppliers = {
        k: dict(want=30, allocation=v, price_multiplier=1)
        for k, v in [("a", 20), ("b", 0)]
    }
    ap = workload(suppliers=suppliers, required=30)
    assert ap["unfilled"] == [dict(ref="a-04-005", supplier="b", ordered=30000)]
    assert sum(r["received"] for r in ap["rows"] if r["supplier"] == "flex") == 10000
    assert sum(r["ordered"] for r in ap["rows"] if r["supplier"] == "a") == 30000
    assert sum(r["accepted"] for r in ap["rows"]) == ap["settled"]
    empty = workload(required=0, cost=0)
    assert empty["rate"] is None and not empty["rows"] and empty["minutes"] == 0


def test_round_reconciliation_and_compatibility():
    pack = load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    ).transformation["competition"]
    pack = dict(pack, operations_profile=operations.OLD_PROFILE)
    section = new_section(
        pack,
        [
            dict(
                key=str(i), name=f"Firm {i}", strategy="cost_leadership", objectives=[]
            )
            for i in range(3)
        ],
    )
    policy = dict(ap_policy="delegated")
    before = section_to_state(section)
    with pytest.raises(DecisionError):
        run_round(section, {"0": [policy, policy]})
    assert section_to_state(section) == before
    with pytest.raises(ValueError):
        CommandV1(key="ap", op="model_ap_policy", choice="anything")
    for period in range(1, 7):
        result = run_round(
            section,
            {
                "0": {1: [policy, {"buy": "kingdee"}], 3: [{"buy": "ai_invoice"}]}.get(
                    period, []
                )
            },
        )
        r = result["0"]
        ap = r["payables"]
        assert (
            ap["policy"] == "delegated"
            and result["1"]["payables"]["policy"] == "review"
        )
        assert ap["rate"] == sum(
            bool(x["cleared"] and not x["issue"]) for x in ap["rows"]
        ) / len(ap["rows"])
        assert r["kpis"]["ap_match"] == ap["rate"]
        assert ap["settled"] == round(r["ops"]["production_cost"] * 1e8)
        assert ap["minutes"] == sum(x["minutes"] for x in ap["rows"])
        assert r["ops"]["unit_run_cost"] == pytest.approx(
            r["income_statement"]["unit_run_cost"]
        )
        assert r["balance_sheet"]["balanced"] and r["cash_flow"]["reconciles"]
    assert ap["sources"]["ai_invoice_matching"] == "ai_invoice"
    state = section_to_state(section)
    assert section_from_state(pack, state).teams[0].ap_policy == "delegated"
    for firm in state["teams"]:
        for key in ("ap_version", "ap_policy", "ap_last_rate"):
            del firm[key]
    state.pop(operations.SETTING)
    legacy = section_from_state(
        {k: v for k, v in pack.items() if k != operations.SETTING}, state
    )
    assert "payables" not in run_round(legacy, {})["0"]


def test_delegated_accepts_legitimate_partial_receipts_only_under_new_policy():
    options = dict(
        policy="delegated",
        quality=1,
        caps={"ai_invoice_matching": 1, "data_integration": 1},
        suppliers={"a": dict(want=750, allocation=600, price_multiplier=1)},
    )
    old = workload(**options)
    new = workload(**options, controls=True)
    strict = workload(**dict(options, policy="strict"), controls=True)
    assert (old["threshold"], new["threshold"], strict["threshold"]) == (85, 80, 95)
    assert new["settled"] == old["settled"] == strict["settled"]
    assert new["matched"] > old["matched"] == strict["matched"] == 0
    assert all(
        r["confidence"] == 80 and r["ordered"] > r["received"] == r["billed"]
        for r in new["rows"]
        if r["first"]
    )
