"""W14J. Reuse the same firm and checkpoint for each controlled close."""

import json
from copy import deepcopy

import pytest

from app.transformation import (
    competition,
    operations,
    strategic_alignment,
)
from scripts.w14_diagnostics import opening
from scripts.w14e_stacks import OBJECTIVE, STRATEGY, technology


def section():
    return competition.section_from_state(*json.loads(opening(True, True, True, True)))


def test_checkpoint_and_inherited_records():
    _, old, inherited = json.loads(opening(True, True, True))
    block, state, history = json.loads(opening(True, True, True, True))
    assert history == inherited
    assert state.pop(operations.STRATEGIC_ALIGNMENT) is True
    assert state == old
    with pytest.raises(competition.DecisionError, match="Strategic alignment"):
        competition.section_from_state(block, state, history)


@pytest.fixture(scope="module")
def ready():
    s = section()
    for t in range(1, 6):
        commands = {}
        for key, stack, i in (
            ("1", "service", 2),
            ("2", "plant", 0),
            ("3", "service", 0),
            ("4", "plant", 2),
        ):
            choices = (
                [dict(strategy=STRATEGY[i]), dict(objectives=[OBJECTIVE[i]])]
                if t == 1
                else []
            )
            commands[key] = choices + technology(stack, t)
        results = competition.run_round(s, commands)
        for key, product in (("1", "salesforce"), ("2", "siemens_mes")):
            assert "alignment" not in results[key]["option_meta"].get(product, {})
    return s


def close(ready, adoption=0, **conditions):
    s = deepcopy(ready)
    commands = {
        str(i): technology(stack, 6)
        for i, stack in enumerate(["service", "plant", "service", "plant"], 1)
    }
    status = dict(integration=None, kingdee=False, stock_database=False)
    status.update(conditions)
    effects = {
        key: dict(receipt_conditions=status, unit_adoption_delta=adoption)
        for key in commands
    }
    return competition.run_round(s, commands, effects)


def test_ordinary_benefits_and_adoption(ready):
    records = close(ready)
    for key, product, cap in (
        ("1", "salesforce", "customer_360"),
        ("2", "siemens_mes", "production_execution"),
    ):
        match = records[key]["option_meta"][product]["alignment"]
        assert 0 < match["gains"][cap] < records[key]["capabilities"][cap] <= 1
        other = records[str(int(key) + 2)]
        assert "alignment" not in other["option_meta"][product]
        assert other["capabilities"][cap] > 0
    low = close(ready, -1)
    assert not low["1"]["option_meta"]["salesforce"]["alignment"]["gains"]
    assert low["1"]["market_evidence"].get("negotiated", 0) == 0
    assert not low["2"]["option_meta"]["siemens_mes"]["alignment"]["gains"]
    proof = records["1"]["market_evidence"]
    assert 0 < proof["negotiated"] < proof["premium"] <= 0.08


@pytest.mark.parametrize("issue", ["failed", "delayed"])
def test_crm_requires_connection_plant_uses_local_inventory(ready, issue):
    r = close(ready, integration=issue)
    assert r["1"]["payables"]["sales"]["interruption"] == issue
    match = r["1"]["option_meta"]["salesforce"]["alignment"]
    assert match["blocked"] == issue and not match["gains"]
    assert r["1"]["capabilities"]["customer_360"] > 0
    assert "negotiated" not in r["1"]["market_evidence"]
    assert r["2"]["option_meta"]["siemens_mes"]["alignment"]["gains"]


def test_stock_outage(ready):
    r = close(ready, stock_database=True)
    for key, product in [("1", "salesforce"), ("2", "siemens_mes")]:
        assert (
            r[key]["option_meta"][product]["alignment"]["blocked"] == "stock_database"
        )


def test_configured_offer_limits_increment():
    m = dict(gains={}, account_use={}, rate=1)
    assert strategic_alignment.apply(m, "sales_pipeline", 0.6, 0.1) == pytest.approx(
        0.7
    )
    assert strategic_alignment.apply(m, "customer_360", 0.9, 0.8) == 1
    assert strategic_alignment.follow_up({"crm": {"alignment": m}}) == pytest.approx(
        0.1
    )


def test_multiple_objectives_do_not_stack_and_disruption_pauses_use(ready):
    from types import SimpleNamespace

    firm = deepcopy(ready.teams[0])
    firm.strategy = "customer_supplier_intimacy"
    firm.objectives = ["innovation", "customer_supplier_intimacy"]
    delivery = SimpleNamespace(modules={"offline": []})
    match = strategic_alignment.match(ready.pack, firm, "collab", 1, 6, delivery)
    assert match["rate"] == pytest.approx(0.08 / 0.14)
    assert match["objective"] == "customer_supplier_intimacy"
    firm.objective_disruption_until = 6
    paused = strategic_alignment.match(ready.pack, firm, "collab", 1, 6, delivery)
    assert paused["rate"] == 0 and paused["blocked"] == "transition"
    firm.objectives = []
    assert strategic_alignment.match(ready.pack, firm, "collab", 1, 7, delivery) is None


def test_reporting_waits_for_fresh_data():
    from types import SimpleNamespace

    delivery = SimpleNamespace(
        t=6, modules=dict(offline=[], database_refresh={"mysql": 0})
    )
    assert strategic_alignment.interruption("mysql", delivery) == "stale"
    delivery.modules["database_refresh"]["mysql"] = 5
    delivery.modules["services"] = {}
    delivery.modules["books"] = {
        k: {"owner": "legacy"} for k in ["orders", "inventory"]
    }
    delivery.state = {"route": "auto"}
    delivery.down = lambda *_: False
    assert strategic_alignment.interruption("mysql", delivery) == "file"
    delivery.modules["services"]["integration"] = 4
    delivery.link_issue = lambda _: None
    assert strategic_alignment.interruption("mysql", delivery) is None


def test_bonus_cannot_grow_beyond_full_use(ready):
    from types import SimpleNamespace

    firm = deepcopy(ready.teams[0])
    firm.strategy = "cost_leadership"
    firm.objectives = ["operational_excellence"]
    delivery = SimpleNamespace(modules={"offline": []})
    match = strategic_alignment.match(
        ready.pack, firm, "process_automation_kit", 1, 6, delivery
    )
    assert match["rate"] == 1
    assert strategic_alignment.apply(match, "process_automation", 0.9, 0.8) == 1
