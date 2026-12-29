"""Isolate information access and handoff effects on the same AP documents."""

import pytest

from app.transformation.payables import process
from app.transformation.team_tasks import task


def _row(**changes):
    return (
        dict(
            ref="1-01-001",
            actor="Finance",
            issue="Price",
            first=False,
            cleared=False,
            reason="Discrepancy",
            minutes=47,
            interruption=None,
        )
        | changes
    )


def test_price_guide_and_handoff_are_independent():
    row = _row()
    original = task(row, 0, 0, "shared")
    assert original == dict(
        ref=row["ref"],
        kind="Price",
        department="Purchasing",
        base_minutes=47,
        search_minutes=8,
        handoff_minutes=8,
        saved_minutes=0,
        minutes=47,
        source="Manual lookup",
        channel="Manual handoff",
    )
    shared = task(row, 10000, 5000, "shared")
    limited = task(row, 10000, 5000, "limited")
    assert shared["source"] == "Price guide"
    assert limited["source"] == "Guide unavailable"
    assert shared["minutes"] == 35 and limited["minutes"] == 43
    assert shared["channel"] == limited["channel"] == "Shared workspace"
    assert shared["handoff_minutes"] == limited["handoff_minutes"] == 4
    assert shared["search_minutes"] == 0 and limited["search_minutes"] == 8
    assert task(row, 10000, 5000, "offline") == limited
    assert row == _row()


def test_quantity_exception_and_missing_evidence_use_one_correction():
    row = _row(
        issue="Quantity",
        interruption="failed",
        minutes=57,
        reason="Finance verified original documents after interruption",
    )
    shared = task(row, 10000, 10000, "shared")
    assert shared == task(row, 10000, 10000, "limited")
    assert shared["source"] == "Quantity guide"
    assert shared["kind"] == "Quantity" and shared["department"] == "Warehouse"
    assert shared["minutes"] == 15 + 12 + 4 + 10
    assert task(row, 10000, 10000, "offline")["minutes"] == shared["minutes"] + 8


@pytest.mark.parametrize(
    "reason, interruption, minutes",
    [
        ("Receipt unavailable", None, 27),
        ("Finance verified original documents after interruption", "delayed", 32),
    ],
)
def test_missing_receipt_allocates_only_review_minutes(reason, interruption, minutes):
    row = _row(issue="", reason=reason, interruption=interruption, minutes=minutes)
    shared = task(row, 10000, 10000, "limited")
    assert shared["kind"] == "Missing receipt"
    assert shared["minutes"] == minutes - 8
    assert shared["saved_minutes"] == 8
    assert task(row, 10000, 0, "offline")["minutes"] == minutes


def test_provisional_clearance_reversal_still_costs_25_minutes():
    row = _row(actor="AI", reason="Within policy", cleared=True, minutes=46)
    assert task(row, 10000, 10000, "shared")["minutes"] == 1 + 4 + 25


@pytest.mark.parametrize(
    "row",
    [
        _row(issue="", reason="Documents agree", minutes=15, cleared=True, first=True),
        _row(issue="", actor="AI", reason="Human sign-off required", minutes=13),
        _row(issue="", actor="AI", reason="Below threshold", minutes=13),
        _row(
            issue="",
            reason="Finance verified original documents after interruption",
            interruption="ai_invoice",
            minutes=30,
        ),
    ],
)
def test_routine_and_signoff_have_no_artificial_savings(row):
    result = task(row, 10000, 10000, "shared")
    assert result == task(row, 0, 0, "offline")
    assert result["kind"] == "Routine" and result["department"] == "Finance"
    assert result["saved_minutes"] == 0
    assert result["minutes"] == row["minutes"]


def test_half_up_rounding_and_adoption():
    row = _row()
    assert task(row, 624, 624, "shared")["saved_minutes"] == 0
    assert task(row, 625, 625, "shared")["saved_minutes"] == 2
    assert task(row, 2500, 7500, "shared")["saved_minutes"] == 8


def test_replay_on_actual_payables_lots():
    report = process(
        period=1,
        firm="1",
        suppliers={},
        required=0,
        cost=1,
        caps={},
        sources={},
        uptime=1,
        quality=0,
        policy="review",
        receipt_lots=[("vendor", 5000, 5000, 1000000, 5000)] * 100,
    )
    manual = [task(row, 0, 0, "shared") for row in report["rows"]]
    assisted = [task(row, 7500, 5000, "shared") for row in report["rows"]]
    assert {r["kind"] for r in manual} == {
        "Price",
        "Quantity",
        "Missing receipt",
        "Routine",
    }
    assert sum(r["minutes"] for r in manual) == report["minutes"]
    assert sum(r["minutes"] for r in assisted) < report["minutes"]
    for a, b in zip(manual, assisted, strict=True):
        assert a["ref"] == b["ref"]
        assert b["minutes"] + b["saved_minutes"] == a["minutes"]
        assert (
            b["minutes"] - b["search_minutes"] - b["handoff_minutes"]
            == a["minutes"] - a["search_minutes"] - a["handoff_minutes"]
        )


@pytest.mark.parametrize(
    "changes",
    [
        dict(actor="unknown"),
        dict(issue="unknown"),
        dict(first=True),
        dict(first=0),
        dict(cleared=1),
        dict(minutes=20),
        dict(minutes=True),
        dict(minutes=30.5),
        dict(interruption=False),
        dict(interruption="failed", cleared=True),
        dict(ref=" "),
        dict(reason=None),
    ],
)
def test_malformed_task(changes):
    with pytest.raises(ValueError):
        task(_row(**changes), 10000, 0, "shared")


@pytest.mark.parametrize(
    "settings",
    [
        (-1, 0, "limited"),
        (10001, 0, "shared"),
        (0, False, "shared"),
        (0, 0.5, "limited"),
        (0, 10001, "offline"),
        (0, 0, "wrong"),
    ],
)
def test_malformed_settings(settings):
    with pytest.raises(ValueError):
        task(_row(), *settings)
