"""E2 paired trials, interrupted cutover, retirement and AP controls."""

import json
from copy import deepcopy
from pathlib import Path

import pytest
from app.simulation.content import load_runtime_pack
from app.transformation import operations as ops, receipt_delivery as rd
from app.transformation.competition import (
    new_section,
    run_round,
    section_to_state,
    section_from_state,
    DecisionError,
)

CLEAR = {**dict.fromkeys(rd.BASE_RISK, False), "integration": None}


@pytest.fixture(scope="module")
def content():
    return load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    ).transformation


def section(content, version=ops.WORKFORCE_PROFILE):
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


def test_staff_competes_with_migration(content):
    base = section(content)
    step(base, [dict(buy="kingdee"), dict(ap_staff="lean")])
    step(base)
    data = []
    for policy in ("lean", "support"):
        s = reload(base)
        report = step(s, [dict(ap_parallel="kingdee"), dict(ap_staff=policy)])[
            "payables"
        ]
        data.append(report)
        w = report["workforce"]
        assert w["project_minutes"] + w["processing_minutes"] == w["used"]
        assert report["migration"]["comparison_cents"] == report["credit"]["closing"]
        assert report["credit"]["owner"] == "erp"
        entries = s.teams[0].ledger.round_entries(3)

        def cost(category):
            return round(
                -sum(e["cash_effect"] for e in entries if e["category"] == category)
                * 100_000_000
            )

        assert cost("ap_migration") == 1_000_000
        assert cost("ap_staff") == w["staff_cost"]
        assert cost("ap_overtime") == w["overtime_cents"]
        following = step(s, [dict(ap_lifecycle="cancel")])["payables"]
        if policy == "lean":
            assert following["credit"]["late_cents"] > 0
        assert not s.teams[0].register["migration"]["shadow"]
        with pytest.raises(DecisionError):
            step(s, [dict(ap_transfer="kingdee")])
    lean, extra = data
    assert lean["credit"]["received_cents"] == extra["credit"]["received_cents"]
    assert lean["workforce"]["backlog_count"] > extra["workforce"]["backlog_count"]
    assert lean["credit"]["recognized"] < extra["credit"]["recognized"]


def test_interrupted_handover_and_retirement(content):
    s = section(content)
    step(s, [dict(buy="kingdee"), dict(ap_staff="support")])
    step(s)
    before = step(s, [dict(ap_parallel="kingdee")], server_room=True)["payables"]
    s = reload(s)
    switched = step(s, [dict(ap_transfer="kingdee")], kingdee=True)["payables"]
    pending = switched["delivery"]["pending"]
    assert len(pending) == len(before["rows"]) + len(switched["rows"])
    assert all(x["target"] == "kingdee" for x in pending)
    assert (
        switched["credit"]["transfer"]["imported"]
        == before["credit"]["closing"] - switched["settled"]
    )
    saved = section_to_state(s)
    with pytest.raises(DecisionError, match="pre-switch"):
        step(s, [dict(ap_lifecycle="retire")])
    assert section_to_state(s) == saved
    replay = reload(s)
    a = step(s)
    assert a == step(replay)
    assert len(a["payables"]["delivery"]["recovered"]) == len(pending)
    assert a["payables"]["migration"]["retention_cost"] == 150000
    r = step(s, [dict(ap_lifecycle="retire")])["payables"]
    assert r["migration"]["retention_cost"] == 0
    assert reload(s).teams[0].register["migration"]["retired"] == ["erp"]
    with pytest.raises(DecisionError):
        step(s, [dict(ap_lifecycle="rollback")])
    assert step(s)["payables"]["migration"] is None


def test_host_binding_and_queue_integrity(content):
    s = section(content)
    for option in ("onprem", "cloud", "custom_erp"):
        step(s, [dict(buy=option)])
    for _ in range(3):
        step(s)
    step(s, [dict(ap_parallel="custom_erp", host="onprem")])
    with pytest.raises(DecisionError, match="same ERP"):
        step(s, [dict(ap_transfer="custom_erp", host="cloud")])
    r = step(s, [dict(ap_transfer="custom_erp", host="onprem")])["payables"]
    assert r["delivery"]["host"] == "onprem"
    s = section(content)
    step(s, [dict(ap_staff="lean")], server_room=True)
    s.teams[0].register["unverified"][0]["ref"] = "B-01-001"
    with pytest.raises(ValueError, match="backlog"):
        reload(s)


def test_student_lab_same_receipts_different_queues(content):
    s = new_section(
        ops.configure(content, ops.WORKFORCE_PROFILE)["competition"],
        [dict(key="1", name="Ampfield Energy", strategy="cost_leadership")],
    )

    def quarter(company, *commands):
        return run_round(
            company, {"1": list(commands)}, {"1": {"receipt_conditions": CLEAR}}
        )["1"]["payables"]

    quarter(s, dict(buy="kingdee", addons={"automation": 100}), dict(ap_staff="lean"))
    quarter(s)
    assert len(s.teams[0].register["unverified"]) == 7
    receipts = []
    for policy, completed, late in (
        ("lean", 47, 551602680),
        ("standard", 69, 316596731),
        ("support", 98, 0),
    ):
        branch = reload(s)
        p = quarter(branch, dict(ap_staff=policy), dict(ap_parallel="kingdee"))
        receipts.append([(r["ref"], r["accepted"], r["received"]) for r in p["rows"]])
        assert len(p["rows"]) == 91
        assert p["workforce"]["completed_count"] == completed
        assert p["workforce"]["backlog_count"] == 98 - completed
        assert p["workforce"]["project_minutes"] == 765
        next_close = quarter(
            branch, dict(ap_staff="support"), dict(ap_transfer="kingdee")
        )
        assert next_close["credit"]["late_cents"] == late
    assert receipts[0] == receipts[1] == receipts[2]
