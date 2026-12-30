"""Matched W14E deployments, outage isolation and history replay."""

import json
import pytest
from test_ap_migration import reload
from app.transformation import company_history, competition, erp_routes, operations
from scripts.w14e_stacks import opening, technology
from scripts.w11_pilot import command


@pytest.fixture(scope="module")
def inherited():
    return opening(market_rules=True, erp_sharing=True)


def play(inherited, stack):
    block, state, h = json.loads(inherited)
    s = competition.section_from_state(block, state, h)
    for t in range(1, 7):
        r = competition.run_round(
            s,
            {"1": technology(stack, t)},
            {
                "1": {
                    "receipt_conditions": {
                        "integration": "failed",
                        "kingdee": False,
                        "stock_database": False,
                    }
                }
            },
        )["1"]
        if t == 5:
            assert not r["payables"]["sales"]["connected"]
    return reload(s), r["payables"]


def close(s, actions=(), **overrides):
    conditions = dict(kingdee=False, stock_database=False, integration=None)
    conditions.update(overrides)
    return competition.run_round(
        s, {"1": list(actions)}, {"1": {"receipt_conditions": conditions}}
    )["1"]["payables"]


def test_same_database_outages_and_rollback(inherited):
    s, p = play(inherited, "erp_only")
    assert p["delivery"]["route"] == "native" and p["sales"]["connected"]
    assert all(r["receipt_path"] == "native" for r in p["rows"])
    manual = close(reload(s), [dict(ap_route="manual")])
    assert manual["delivery"]["route"] == "file" and manual["sales"]["connected"]
    rollback = close(reload(s), [command("inventory", "legacy", "rollback")])
    assert (
        rollback["delivery"]["route"] == "file" and not rollback["sales"]["connected"]
    )
    outage = close(s, kingdee=True)
    assert (
        outage["sales"]["interruption"] == "kingdee" and outage["delivery"]["pending"]
    )
    restored = close(reload(s))
    assert restored["sales"]["connected"] and restored["delivery"]["recovered"]
    assert all(r["via"] == "native" for r in restored["delivery"]["recovered"])
    company_history.project(s.teams[0].records, "1")
    old = dict(s.pack)
    del old[operations.ERP_SHARING]
    with pytest.raises(competition.DecisionError, match="ERP sharing"):
        competition.section_from_state(old, competition.section_to_state(s))


def test_connector_failure_only_hits_external_paths(inherited):
    s, p = play(inherited, "crm")
    assert p["delivery"]["route"] == "native"
    assert p["sales"]["interruption"] == "failed" and not p["delivery"]["pending"]
    assert erp_routes.dispatch(s.teams[0].register["implementations"]) == "integration"
    assert close(s)["sales"]["connected"]
    company_history.project(s.teams[0].records, "1")
    s, p = play(inherited, "scm")
    assert p["delivery"]["route"] == "integration" and p["delivery"]["pending"]
    assert p["sales"]["interruption"] == "failed"


def test_custom_erp_placements():
    state = {
        operations.ERP_SHARING: True,
        "books": {k: dict(owner="custom_erp") for k in ("orders", "inventory")},
        "bindings": dict(orders="cloud", inventory="onprem"),
        "services": {},
    }
    assert erp_routes.dispatch(state) == "file"
    state["services"]["integration"] = 3
    assert erp_routes.dispatch(state) == "integration"
    state["bindings"]["orders"] = "onprem"
    assert erp_routes.dispatch(state) == "native"
    assert not erp_routes.stock_shared(state, "custom_erp", "cloud")
