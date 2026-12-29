"""Finite Finance capacity, work order, conservation and carry-forward."""

from copy import deepcopy
import json

import pytest

from app.transformation.ap_capacity import allocate, settings


def job(ref, minutes):
    return dict(ref=ref, minutes=minutes)


def test_public_policy_settings_are_independent():
    original = settings()
    assert json.loads(json.dumps(original)) == original
    original["lean"]["limit"] = 200
    assert allocate("lean", 0, 0, [])["available"] == 1920


@pytest.mark.parametrize(
    "policy, regular, limit, fee",
    [("standard", 1920, 480, 0), ("lean", 1920, 0, 0), ("support", 2880, 480, 80000)],
)
def test_capacity_cost_and_conservation(policy, regular, limit, fee):
    for requested in (0, regular - 1, regular, regular + 1, regular + limit, 5000):
        tasks = [job("a", requested)] if requested else []
        report = allocate(policy, 0, 0, tasks)
        assert report["regular"] == regular
        assert report["limit"] == limit
        assert report["available"] == regular + limit
        assert report["used"] == min(requested, regular + limit)
        assert report["used"] + report["backlog_minutes"] == requested
        overtime = min(limit, max(0, requested - regular))
        assert report["overtime_minutes"] == overtime
        assert report["overtime_cents"] == 75 * overtime
        assert report["staff_cost"] == fee


def test_partial_work_keeps_priority_and_does_not_bill_twice():
    tasks = [job("old", 200), job("large", 900), job("small", 20)]
    saved = deepcopy(tasks)
    result = allocate("standard", 1200, 200, tasks)
    assert tasks == saved
    assert result == allocate("standard", 1200, 200, tasks)
    assert result["completed"] == ["old"]
    assert result["remaining"] == [job("large", 100), job("small", 20)]
    assert result["processing_minutes"] == 1000
    assert result["used"] == 2400
    assert result["overtime_cents"] == 36000
    next_round = allocate("lean", 0, 0, result["remaining"] + [job("new", 1800)])
    assert next_round["completed"] == ["large", "small", "new"]
    assert not next_round["remaining"]
    assert next_round["overtime_cents"] == 0
    assert next_round["processing_minutes"] + result["processing_minutes"] == 2920


def test_project_precedes_recovery_and_recovery_precedes_verification():
    tasks = [job("invoice", 1800)]
    first = allocate("standard", 2300, 150, tasks)
    assert first["project_minutes"] == 2300
    assert first["retry_minutes"] == 100
    assert first["retry_remaining"] == 50
    assert first["completed"] == []
    assert first["remaining"] == tasks
    assert first["processing_minutes"] == 0
    assert first["backlog_minutes"] == 1800
    second = allocate("lean", 0, first["retry_remaining"], first["remaining"])
    assert second["retry_minutes"] == 50
    assert second["retry_remaining"] == 0
    assert second["used"] == 1850
    assert second["completed"] == ["invoice"]
    assert first["used"] + second["used"] == 2300 + 150 + 1800


def test_support_can_prevent_a_project_backlog():
    work = [job("receipt", 2100)]
    assert allocate("standard", 0, 0, work)["backlog_minutes"] == 0
    assert allocate("standard", 600, 0, work)["backlog_minutes"] == 300
    staffed = allocate("support", 600, 0, work)
    assert staffed["completed"] == ["receipt"]
    assert staffed["staff_cost"] == 80000
    assert staffed["overtime_minutes"] == 0


@pytest.mark.parametrize(
    "policy, project, retry, tasks",
    [
        ("other", 0, 0, []),
        ([], 0, 0, []),
        ("lean", 1921, 0, []),
        ("standard", -1, 0, []),
        ("standard", False, 0, []),
        ("standard", 0, -1, []),
        ("standard", 0, 1.5, []),
        ("standard", 0, 0, None),
        ("standard", 0, 0, [None]),
        ("standard", 0, 0, [{}]),
        ("standard", 0, 0, [job(" ", 10)]),
        ("standard", 0, 0, [job(None, 10)]),
        ("standard", 0, 0, [job("a", 0)]),
        ("standard", 0, 0, [job("a", -1)]),
        ("standard", 0, 0, [job("a", True)]),
        ("standard", 0, 0, [job("a", 1.5)]),
        ("standard", 2400, 20, [job("a", 1), job("a", 1)]),
    ],
)
def test_invalid_work_refused_even_if_queue_is_full(policy, project, retry, tasks):
    with pytest.raises(ValueError):
        allocate(policy, project, retry, tasks)
