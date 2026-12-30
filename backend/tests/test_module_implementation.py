"""Replay the operating company's module deployments, including disconnected closes."""

from copy import deepcopy
from pathlib import Path

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import (
    company_history,
    handover,
    implementation as im,
    operations,
)
from app.transformation.competition import (
    DecisionError,
    section_from_state,
    section_to_state,
)
from test_ap_migration import step, reload


@pytest.fixture(scope="module")
def inherited():
    pack = load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    )
    c = operations.configure(
        pack.transformation,
        operations.CONTROL_PROFILE,
        enterprise=True,
        implementation=1,
    )
    state, history = handover.generate(
        c, [dict(key="A", name="Company", strategy="cost_leadership", objectives=[])]
    )
    return section_from_state(dict(c["competition"], legacy_year=True), state, history)


def plan(module, target, choice="activate", **changes):
    fields = {k: k for k in im.BOOKS[module].mapped} if choice == "test" else {}
    return dict(
        implementation=dict(
            module=module, target=target, choice=choice, mapping={**fields, **changes}
        )
    )


def blocked(s, actions):
    before = deepcopy(section_to_state(s))
    with pytest.raises(DecisionError):
        step(s, actions)
    assert before == section_to_state(s)


@pytest.mark.parametrize(
    "key,product,signal",
    [
        ("orders", "salesforce", "sales_pipeline"),
        ("receivables", "sap", "gl_consolidation"),
        ("inventory", "scm_suite", "transport_management"),
        ("employees", "workday", "hr_core"),
    ],
)
def test_lifecycle(inherited, key, product, signal):
    s = deepcopy(inherited)
    test = plan(key, product, "test")
    deploy = plan(key, product, "deploy")
    blocked(s, [test])
    step(s, [dict(buy=product)])
    while s.round_no + 1 < s.teams[0].options[product].go_live:
        blocked(s, [test])
        step(s)
    blocked(s, [deploy])
    blocked(s, [test, test])
    spec = im.BOOKS[key]
    broken = plan(key, product, "test", **{spec.mapped[0]: spec.mapped[1]})
    baseline = step(deepcopy(s))
    r = step(s, [broken])
    assert r["support_need"] - baseline["support_need"] == pytest.approx(
        r[im.STATE]["events"][0]["minutes"] / 60
    )
    assert signal not in r["capabilities"]
    assert r[im.STATE]["books"][key]["trial"]["issues"]
    blocked(s, [deploy])
    r = step(s, [test])
    s = reload(s)
    closed = r[im.STATE]["books"][key]
    assert closed["owner"] == "legacy" and not closed["trial"]["issues"]
    assert signal not in r["capabilities"]
    r = step(s, [deploy])
    assert r["capabilities"][signal] > 0
    assert r[im.STATE]["books"][key]["owner"] == product
    assert r[im.STATE]["events"][0]["total"] == closed["total"]
    assert r["payables"]["credit"]["owner"] == "erp"
    assert sum(e["category"] == "implementation" for e in r["ledger_entries"]) == 1
    s = reload(s)
    r = step(s)
    latest = r[im.STATE]["books"][key]
    assert im.scope_info(r, "archive:" + key)["period"] == s.round_no - 2
    tampered = deepcopy(s)
    stored = tampered.teams[0].register[im.STATE]["books"][key]["rows"]
    stored.append({})
    with pytest.raises(DecisionError):
        reload(tampered)
    r = step(s, [plan(key, "legacy", "rollback")])
    assert r[im.STATE]["events"][0]["total"] == latest["total"]
    assert r[im.STATE]["books"][key]["owner"] == "legacy"
    assert signal not in r["capabilities"]
    step(s, [plan(key, product, "retire")])
    blocked(s, [test])
    company_history.project(s.teams[0].records, "A")


def test_parallel_scopes_and_disconnected_copy(inherited):
    s = deepcopy(inherited)
    step(s, [dict(buy="kingdee")])
    step(s, [dict(buy="power_bi")])
    step(
        s,
        [
            dict(buy="integration"),
            dict(ap_parallel="kingdee"),
            plan("orders", "kingdee", "test"),
        ],
    )
    r = step(
        s,
        [
            dict(ap_transfer="kingdee"),
            plan("orders", "kingdee", "deploy"),
            plan("service", "integration"),
            plan("service", "power_bi"),
        ],
    )
    assert r["payables"]["sales"]["connected"]
    assert im.scope_info(r, "product:power_bi")["period"] == 4
    assert im.scope_info(r, "product:workday") is None
    assert im.scope_info(r, "archive:employees") is None
    for t in (5, 6):
        r = step(s, integration="failed")
        assert not r["payables"]["sales"]["connected"]
        assert im.scope_info(r, "product:power_bi")["period"] == 4
        assert im.scope_info(r, "book:orders")["period"] == t
    r = step(reload(s))
    assert im.scope_info(r, "product:power_bi")["period"] == 7
    assert r["payables"]["sales"]["connected"]


def test_multiple_modules_one_erp(inherited):
    s = deepcopy(inherited)
    step(s, [dict(buy="netsuite")])
    step(s)
    keys = ["orders", "inventory", "receivables"]
    step(s, [plan(k, "netsuite", "test") for k in keys])
    step(s, [plan("orders", "netsuite", "cancel")])
    blocked(s, [plan("orders", "netsuite", "deploy")])
    r = step(s, [plan(k, "netsuite", "deploy") for k in keys[1:]])
    assert r[im.STATE]["books"]["orders"]["owner"] == "legacy"
    assert r[im.STATE]["books"]["inventory"]["owner"] == "netsuite"
    assert r[im.STATE]["books"]["receivables"]["owner"] == "netsuite"
    assert r["payables"]["credit"]["owner"] == "erp"


def test_readiness_and_outcome_evidence(inherited):
    from app.transformation.implementation_evidence import observe, ratio

    s = deepcopy(inherited)
    step(s, [dict(buy="salesforce")])
    step(s)
    r = step(s, [plan("orders", "salesforce", "test", order_id="customer")])
    assert r["live_option_costs"]["salesforce"]["opex"] > 0
    assert observe(r)["mapping_errors"] > 0
    assert all(u["adoption"] == 0 for u in r["units"].values())
    step(s, [plan("orders", "salesforce", "test")])
    waiting = step(deepcopy(s))
    deployed = step(reload(s), [plan("orders", "salesforce", "deploy")])
    assert observe(waiting)["adoption"] == 0
    x = observe(deployed)
    assert x["adoption"] > 0 and x["project_minutes"] > 0
    assert x["project_cents"] == 150 * x["project_minutes"]
    assert x["score"] == pytest.approx(sum(deployed["perspectives"].values()) / 4)
    assert deployed["units"]["sales_marketing"]["change_load"] > 0
    assert ratio(0, 0) is None and ratio(0, 3) == 0
    deployed["implementations"]["events"][0]["fee_cents"] += 1
    with pytest.raises(ValueError, match="posted cash"):
        observe(deployed)


def test_deployed_training_is_frozen(inherited):
    from app.transformation.implementation_evidence import observe

    s = deepcopy(inherited)
    step(s, [dict(buy="salesforce", train=0.2)])
    step(s)
    trial = step(s, [plan("orders", "salesforce", "test")])
    assert observe(trial)["seat_coverage"] is None
    step(s, [plan("orders", "salesforce", "deploy")])
    r = step(s, [dict(existing_training="salesforce", train=1)])
    assert observe(r)["seat_coverage"] == 1
    assert observe(reload(s).teams[0].records[-2])["seat_coverage"] == pytest.approx(
        0.2
    )


@pytest.mark.parametrize("key", ["orders", "inventory", "receivables"])
def test_second_erp_holds_current_open_work(inherited, key):
    s = deepcopy(inherited)
    step(s, [dict(buy="kingdee")])
    step(s, [dict(buy="netsuite")])
    step(s, [plan(key, "kingdee", "test")])
    step(s, [plan(key, "kingdee", "deploy")])
    blocked(s, [plan(key, "netsuite", "test")])
    step(s, [plan(key, "legacy", "retire")])
    compared = step(s, [plan(key, "netsuite", "test")])
    assert not compared[im.STATE]["books"][key]["trial"]["issues"]
    s = reload(s)
    moved = step(s, [plan(key, "netsuite", "deploy")])
    assert (
        moved[im.STATE]["events"][0]["total"]
        == compared[im.STATE]["books"][key]["total"]
    )
    assert im.scope_info(moved, "archive:" + key)["period"] == 6
    current = step(s)
    s = reload(s)
    restored = step(s, [plan(key, "kingdee", "rollback")])
    assert (
        restored[im.STATE]["events"][0]["total"]
        == current[im.STATE]["books"][key]["total"]
    )
    assert restored[im.STATE]["books"][key]["owner"] == "kingdee"
    assert restored["payables"]["credit"]["owner"] == "erp"
    company_history.project(s.teams[0].records, "A")
