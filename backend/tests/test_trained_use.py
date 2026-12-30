"""W14A scoring through the enterprise handover, cutover and reload."""

from copy import deepcopy

import pytest
from test_ap_migration import reload, step
from test_module_implementation import plan

from app.simulation.content import load_runtime_pack
from app.transformation import handover, operations, score_evidence, trained_use
from app.transformation.competition import (
    DecisionError,
    section_from_state,
    section_to_state,
)
from scripts.w11_pilot import PACK


@pytest.fixture(scope="module")
def opening():
    c = operations.configure(
        load_runtime_pack(PACK).transformation,
        operations.CONTROL_PROFILE,
        enterprise=True,
        implementation=4,
        trained_use=True,
    )
    state, h = handover.generate(
        c, [dict(key="A", name="Company", strategy="cost_leadership", objectives=[])]
    )
    return section_from_state(dict(c["competition"], legacy_year=True), state, h)


def test_basic_and_host(opening):
    s = reload(opening)
    baseline = step(reload(s))
    r = step(s, [dict(existing_training="email", train=1)])
    assert r["training_summary"]["basic_reach"] == 1
    assert (
        r["income_statement"]["net_income"] < baseline["income_statement"]["net_income"]
    )
    assert r["kpis"]["trained"] == 0
    assert r["firm_score"] == baseline["firm_score"]
    step(s, [dict(buy="cloud")])
    for _ in range(3):
        assert step(s)["kpis"]["trained"] == 0
    old = deepcopy(s.pack)
    del old[operations.TRAINED_USE]
    with pytest.raises(DecisionError, match="Training scoring"):
        section_from_state(old, section_to_state(s))


def test_deployment_retraining_and_evidence(opening):
    s = reload(opening)
    r = step(s, [dict(buy="salesforce", train=0.25, licences=0.5)])
    assert r["training_summary"]["inactive_readiness"] == 0.25
    assert r["kpis"]["trained"] == 0
    for _ in range(3):
        assert step(s)["kpis"]["trained"] == 0
    assert step(s, [plan("orders", "salesforce", "test")])["kpis"]["trained"] == 0
    s = reload(s)
    deployed = step(s, [plan("orders", "salesforce", "deploy")])
    assert deployed["training_summary"]["inactive_readiness"] is None
    assert 0 < deployed["kpis"]["trained"] < 0.125
    before = step(reload(s))
    r = step(s, [dict(existing_training="salesforce", train=1)])
    assert r["kpis"]["trained"] > before["kpis"]["trained"]
    assert r["K19_trained"] == r["kpis"]["trained"]
    firm = s.teams[0]
    history = [(record["round"], record) for record in firm.records]
    evidence = score_evidence.audit(s, firm, history)
    row = next(x for x in evidence["rows"] if x["key"] == "trained")
    assert row["name"] == trained_use.NAME
    assert row["points"] == pytest.approx(5 * r["kpis"]["trained"])
    assert row["numerator"] == pytest.approx(
        sum(x["User equivalents"] for x in row["details"]), abs=0.001
    )
    history[-1][1]["training_summary"]["deployed_apps"] = 33
    with pytest.raises(ValueError, match="Training summary"):
        score_evidence.audit(s, firm, history)


def test_overlapping_products_and_licence_ceiling(opening):
    s = reload(opening)
    step(
        s, [dict(buy="knowledge", train=1, licences=0.5), dict(buy="collab", train=0.5)]
    )
    step(s)
    step(s, [plan("service", "knowledge"), plan("service", "collab")])
    firm = s.teams[0]
    units = {key: dict(adoption=0.8) for key in s.pack["unit_groups"]}

    def measure():
        return trained_use.measure(s.pack, firm, units, s.round_no)

    result = measure()
    assert result["summary"]["deployed_apps"] == 2
    assert result["value"] == pytest.approx((0.5 + 0.8 * 0.5) / 2)
    for u in units.values():
        u["adoption"] = 0
    assert measure()["value"] == 0
