"""Matched guide permissions and an offline company-data investigation."""

import copy
import socket
from pathlib import Path

import pytest
from app.simulation.content import load_runtime_pack
from app.transformation import operations as ops, receipt_delivery, company_snapshot
from app.transformation.competition import new_section, run_round

CLEAR = {**dict.fromkeys(receipt_delivery.BASE_RISK, False), "integration": None}


def step(s, *decisions):
    return run_round(s, {"1": list(decisions)}, {"1": {"receipt_conditions": CLEAR}})[
        "1"
    ]["payables"]


def snapshot(s):
    return company_snapshot.snapshot(
        s.teams[0].records,
        section_id=1,
        instance_id=1,
        team_id=1,
        started_at=None,
        pack_digest="demo",
    )


def test_paired_guide_removal_and_disconnected_analysis(monkeypatch):
    content = load_runtime_pack(
        Path(__file__).resolve().parents[1] / "packs/quellis_transformation_090"
    ).transformation

    def disconnected(*args, **kwargs):
        raise AssertionError("Closing or exporting contacted a remote service")

    monkeypatch.setattr(socket.socket, "connect", disconnected)
    s = new_section(
        ops.configure(content, ops.PEOPLE_PROFILE)["competition"],
        [dict(key="1", name="Ampfield Energy", strategy="cost_leadership")],
    )
    step(s, dict(buy="knowledge"), dict(buy="collab"), dict(ap_staff="lean"))
    step(s)
    shared = step(copy.deepcopy(s), dict(guide_access="shared"))
    limited = step(s, dict(guide_access="limited"))
    for a, b in zip(shared["people"]["tasks"], limited["people"]["tasks"], strict=True):
        if a["kind"] == "Price":
            assert a["search_minutes"] < b["search_minutes"]
            assert a["handoff_minutes"] == b["handoff_minutes"]
        else:
            assert a == b
    assert (
        shared["workforce"]["completed_count"]
        == limited["workforce"]["completed_count"] + 1
    )
    assert shared["credit"]["received_cents"] == limited["credit"]["received_cents"]
    earlier = snapshot(s)
    step(s, dict(guide_access="shared"))
    for _ in range(3):
        step(s)
    step(s, dict(ap_staff="standard"))
    no_price = step(copy.deepcopy(s), dict(guide_access="limited"))
    price = step(s)
    assert no_price["people"]["labor_cents"] - price["people"]["labor_cents"] == 900
    step(s)
    report = snapshot(s)
    assert report["evidence_ids"][:3] == earlier["evidence_ids"]
    tables = {t["key"]: t["rows"] for t in report["tables"]}
    assert len(tables["work_tasks"]) > 1000
    assert sum(row["worked_minutes"] for row in tables["work_tasks"]) == sum(
        row["processing_minutes"] for row in tables["work_summary"]
    )
    assert (
        company_snapshot.download(report)[0]
        == company_snapshot.download(snapshot(s))[0]
    )
    record = s.teams[0].records[8]
    record["ledger_entries"].append(
        next(e for e in record["ledger_entries"] if e["category"] == "ap_overtime")
    )
    with pytest.raises(ValueError, match="labor"):
        snapshot(s)
