"""W14B workload placement and interruption checks."""

from copy import deepcopy

import pytest
from test_ap_migration import reload, step
from test_module_implementation import plan

from app.simulation.content import load_runtime_pack
from app.transformation import handover, operations, implementation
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
        workload_hosts=True,
    )
    state, h = handover.generate(
        c, [dict(key="A", name="Company", strategy="cost_leadership", objectives=[])]
    )
    return section_from_state(dict(c["competition"], legacy_year=True), state, h)


def place(module, target, host, choice="activate"):
    a = plan(module, target, choice)
    a["implementation"]["host"] = host
    return a


def test_idle_and_inventory(opening):
    s = reload(opening)
    baseline = reload(opening)
    for t in range(1, 8):
        actions = {
            1: [dict(buy="cloud")],
            3: [dict(buy="custom_erp")],
            7: [plan("inventory", "custom_erp", "test")],
        }
        r = step(s, actions.get(t, []))
        assert r["kpis"]["uptime"] == step(baseline)["kpis"]["uptime"]
        assert "cloud" not in r["cap_sources"].values()
        assert not r["implementations"]["workloads"]
    assert r["implementations"]["bindings"] == {"trial:inventory": "cloud"}
    s = reload(s)
    deploy = [plan("inventory", "custom_erp", "deploy")]
    down = step(reload(s), deploy, cloud=True)
    r = step(s, deploy, onprem=True)
    assert r["implementations"]["workloads"] == {"inventory": "cloud"}
    assert "cloud" in r["cap_sources"].values()
    assert "cloud" not in down["cap_sources"].values()
    assert r["kpis"]["uptime"] > down["kpis"]["uptime"]
    r = step(s, [plan("inventory", "legacy", "rollback")])
    assert "cloud" not in r["cap_sources"].values()
    assert r["implementations"]["bindings"] == {"standby:inventory": "cloud"}
    assert not step(reload(s), [plan("inventory", "custom_erp", "retire")])[
        "implementations"
    ]["bindings"]


def test_database(opening):
    s = reload(opening)
    step(s, [dict(buy="cloud")])
    step(s, [dict(buy="onprem")])
    step(s, [dict(buy="mysql")])
    step(s)
    for cmd in [plan("service", "mysql"), place("service", "mysql", "hybrid_plat")]:
        with pytest.raises(DecisionError, match="live host"):
            step(reload(s), [cmd])
    r = step(s, [place("service", "mysql", "cloud")], onprem=True)
    assert r["implementations"]["workloads"] == {"mysql": "cloud"}
    assert "cloud" not in r["cap_sources"].values()
    assert implementation.scope_info(r, "product:mysql")["period"] == 5
    r = step(reload(s), cloud=True)
    assert r["implementations"]["offline"] == ["cloud"]
    assert implementation.scope_info(r, "product:mysql")["period"] == 5
    assert implementation.scope_info(step(s), "product:mysql")["period"] == 6
    corrupted = deepcopy(s)
    corrupted.teams[0].register["implementations"]["bindings"].clear()
    with pytest.raises(DecisionError, match="assignment"):
        reload(corrupted)
    old = deepcopy(s.pack)
    del old[operations.WORKLOAD_HOSTS]
    with pytest.raises(DecisionError, match="Host rules"):
        section_from_state(old, section_to_state(s))


def test_independent_hosts(opening):
    s = reload(opening)
    for t in range(1, 8):
        actions = {
            1: [dict(buy="cloud")],
            2: [dict(buy="onprem")],
            3: [dict(buy="custom_erp")],
            7: [
                dict(ap_parallel="custom_erp", host="onprem"),
                place("inventory", "custom_erp", "cloud", "test"),
            ],
        }
        step(s, actions.get(t, []))
    deploy = [
        dict(ap_transfer="custom_erp", host="onprem"),
        plan("inventory", "custom_erp", "deploy"),
    ]
    r = step(reload(s), deploy, onprem=True)
    assert r["implementations"]["workloads"] == {
        "inventory": "cloud",
        "payables": "onprem",
    }
    assert r["implementations"]["offline"] == ["onprem"]
    assert "cloud" in r["cap_sources"].values()
    assert "onprem" not in r["cap_sources"].values()
    assert r["payables"]["delivery"]["pending"]
    other = step(reload(s), deploy, cloud=True)
    assert not other["payables"]["delivery"]["pending"]
    assert r["kpis"]["uptime"] > other["kpis"]["uptime"]


def test_order_outage_preserves_invoice_delivery(opening):
    s = reload(opening)
    actions = {
        1: [dict(buy="cloud")],
        2: [dict(buy="onprem")],
        3: [dict(buy="custom_erp")],
        7: [
            dict(buy="integration"),
            dict(ap_parallel="custom_erp", host="onprem"),
            place("orders", "custom_erp", "cloud", "test"),
        ],
        8: [
            plan("service", "integration"),
            dict(ap_transfer="custom_erp", host="onprem"),
            plan("orders", "custom_erp", "deploy"),
        ],
    }
    for t in range(1, 9):
        r = step(s, actions.get(t, []))
    assert r["payables"]["sales"]["connected"]
    r = step(s, cloud=True)
    assert not r["payables"]["sales"]["connected"]
    assert r["payables"]["sales"]["interruption"] == "cloud"
    assert not r["payables"]["delivery"]["pending"]
    assert step(reload(s))["payables"]["sales"]["connected"]
