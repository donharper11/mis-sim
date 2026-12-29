"""Exercise service isolation, durable delivery and journal invariants."""

import json
from copy import deepcopy
from pathlib import Path

import pytest
from app.simulation.content import load_runtime_pack
from app.simulation.types import CommandV1
from app.transformation import operations as ops, receipt_delivery as rd
from app.transformation.competition import (
    new_section,
    run_round,
    section_to_state,
    section_from_state,
    DecisionError,
)
from app.transformation.runtime import model_decisions

CLEAR = {**dict.fromkeys(rd.BASE_RISK, False), "integration": None}


@pytest.fixture(scope="module")
def content():
    return load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    ).transformation


def section(content, version=ops.PROFILE):
    return new_section(
        ops.configure(content, version)["competition"],
        [dict(key="A", name="A", strategy="cost_leadership")],
    )


def step(s, decisions=(), **faults):
    return run_round(
        s, {"A": list(decisions)}, {"A": {"receipt_conditions": {**CLEAR, **faults}}}
    )["A"]


def reload(s):
    return section_from_state(
        s.pack,
        json.loads(json.dumps(section_to_state(s))),
        records_by_team={team.key: deepcopy(team.records) for team in s.teams},
    )


@pytest.fixture(scope="module")
def managed(content):
    s = section(content)
    step(s, [dict(buy="kingdee", addons={"automation": 100})])
    step(s)
    step(s, [dict(ap_transfer="kingdee"), dict(buy="integration")])
    step(s, [dict(buy="ai_invoice")])
    step(s)
    return s


@pytest.fixture(scope="module")
def custom(content):
    s = section(content)
    step(s, [dict(buy="onprem")])
    step(s, [dict(buy="cloud")])
    step(s, [dict(buy="custom_erp", addons={"automation": 100})])
    for _ in range(3):
        step(s)
    return s


@pytest.mark.parametrize("host", ops.HOSTS)
def test_binding_and_scoped_outage(custom, managed, host):
    s = reload(custom)
    with pytest.raises(DecisionError):
        step(s, [dict(ap_transfer="custom_erp")])
    cmd = CommandV1(
        key="ap_transfer", op="model_ap_transfer", choice="custom_erp", target=host
    )
    step(s, model_decisions([cmd.model_dump()]))
    s = reload(s)
    other = next(k for k in ops.HOSTS if k != host)
    normal = step(reload(s))
    assert normal["payables"] == step(reload(s), **{other: True})["payables"]
    failure = step(s, **{host: True})
    r = failure["payables"]
    assert r["delivery"]["host"] == host
    assert all(
        x["actor"] == "Finance" and x["interruption"] == host and not x["first"]
        for x in r["rows"]
    )
    assert r["rate"] == 0 and r["overtime"] > normal["payables"]["overtime"]
    assert failure["balance_sheet"]["balanced"]
    assert (
        step(reload(managed))["payables"]
        == step(reload(managed), **{host: True})["payables"]
    )


@pytest.mark.parametrize("fault", ["failed", "delayed"])
def test_retry_and_manual_bypass(managed, fault):
    s = reload(managed)
    normal = step(reload(s))["payables"]
    r = step(s, integration=fault)["payables"]
    assert r["credit"]["closing"] == normal["credit"]["closing"]
    assert r["settled"] == normal["settled"]
    assert r["minutes"] > normal["minutes"] and r["rate"] < normal["rate"]
    assert all(
        x["actor"] == "Finance" and x["interruption"] == fault for x in r["rows"]
    )
    d = r["delivery"]
    assert len(d["pending"]) == len(r["rows"]) and not d["recovered"]
    last = d["last_complete"]
    s = reload(s)
    again = step(s, integration="failed")["payables"]
    assert again["delivery"]["last_complete"] == last
    assert len(again["delivery"]["pending"]) == len(r["rows"]) + len(again["rows"])
    s = reload(s)
    expected = step(reload(s))["payables"]
    actual = step(s, [dict(ap_route="manual")], integration="failed")["payables"]
    assert "data_integration" not in actual["sources"]
    assert actual["credit"] == expected["credit"]
    rec = actual["delivery"]["recovered"]
    assert {x["ref"] for x in rec} == {x["ref"] for x in again["delivery"]["pending"]}
    assert len(rec) == len(again["delivery"]["pending"])
    assert not actual["delivery"]["pending"]
    assert all(x["via"] == "file" for x in rec)
    assert actual["delivery"]["last_complete"] == actual["period"]
    assert actual["delivery"]["last_feed"] == d["last_feed"] < actual["period"]
    assert actual["minutes"] == sum(x["minutes"] for x in actual["rows"]) + 6 * len(rec)
    assert step(s)["payables"]["delivery"]["route"] == "file"
    recovered = step(reload(s), [dict(ap_route="auto")])["payables"]
    assert recovered["delivery"]["route"] == "integration"
    assert recovered["delivery"]["recovered"] == []
    assert all(
        x["invoice"] not in {m["ref"] for m in rec}
        for x in recovered["credit"]["payments"]
    )


def test_agent_outage_only_affects_its_own_work(managed):
    normal = step(reload(managed))["payables"]
    failed = step(reload(managed), ai_invoice=True)["payables"]
    assert any(x["actor"] == "AI" for x in normal["rows"])
    for x, y in zip(normal["rows"], failed["rows"], strict=True):
        if x["actor"] == "AI":
            assert y["actor"] == "Finance" and not y["cleared"]
        else:
            assert x == y
    assert not failed["delivery"]["pending"]


def test_bad_queue_refused(managed):
    s = reload(managed)
    step(s, stock_database=True)
    q = s.teams[0].register["delivery"]["pending"]
    q.append(deepcopy(q[0]))
    with pytest.raises(DecisionError):
        reload(s)


def test_v2_unchanged(content):
    s = section(content, ops.CREDIT_PROFILE)
    with pytest.raises(DecisionError):
        step(s, [dict(ap_route="manual")])
    r = step(s)["payables"]
    assert r["version"] == 2 and "delivery" not in r
    assert "delivery" not in reload(s).teams[0].register


def test_redundancy_on_the_selected_host(custom, monkeypatch):
    # Pick a deterministic incident between the standard and protected thresholds.
    monkeypatch.setattr(rd, "draw", lambda t, w, key: 0.05 if key == "onprem" else 0.9)

    def run(onprem, cloud):
        s = reload(custom)
        for key, pct in (("onprem", onprem), ("cloud", cloud)):
            s.teams[0].options[key].addons["security"] = pct
        return run_round(s, {"A": [dict(ap_transfer="custom_erp", host="onprem")]})[
            "A"
        ]["payables"]

    assert run(0, 100)["delivery"]["pending"]
    assert not run(100, 0)["delivery"]["pending"]


def test_connector_improvement_and_retry_do_not_repost(managed, monkeypatch):
    monkeypatch.setattr(
        rd, "draw", lambda t, w, key: 0.12 if key == "integration" else 0.9
    )
    basic = reload(managed)
    better = reload(managed)
    better.teams[0].options["integration"].addons["integration"] = 100
    late = run_round(basic, {})["A"]["payables"]
    assert all(r["interruption"] == "delayed" for r in late["rows"])
    assert not run_round(better, {})["A"]["payables"]["delivery"]["pending"]
    before = reload(basic)
    first = step(basic)
    replay = step(before)
    assert first == replay
    assert len(first["payables"]["delivery"]["recovered"]) == len(late["rows"])
    assert not step(basic)["payables"]["delivery"]["recovered"]
    assert first["balance_sheet"]["balanced"]


def test_cutover_redirects_pending_copies_without_rewriting_history(content):
    s = section(content)
    step(s, [dict(buy="kingdee")])
    original = step(s, stock_database=True)["payables"]["delivery"]
    assert original["pending"]
    result = step(s, [dict(ap_transfer="kingdee")])["payables"]
    assert all(m["target"] == "erp" for m in original["pending"])
    recovered = result["delivery"]["recovered"]
    assert {m["ref"] for m in recovered} == {m["ref"] for m in original["pending"]}
    assert all(m["target"] == "kingdee" for m in recovered)
    assert (
        result["credit"]["closing"]
        == result["credit"]["transfer"]["imported"] + result["credit"]["recognized"]
    )
