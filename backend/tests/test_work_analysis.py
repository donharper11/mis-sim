"""Whole-population productivity by original source and actual quarter worked."""

from copy import deepcopy

import pytest

from app.transformation import ap_capacity, team_tasks, work_analysis


def _row(t, i, issue=""):
    return dict(
        ref=f"F-1-{t:02}-{i:03}",
        issue=issue,
        actor="Finance" if issue else "ERP",
        cleared=not issue,
        first=not issue,
        reason="Discrepancy" if issue else "Documents agree",
        minutes=47 if issue else 1,
        interruption=None,
    )


def _close(t, rows, opening=(), project=0, access="shared"):
    tasks = [team_tasks.task(x, 10_000, 10_000, access) for x in rows]
    people = dict(access=access, knowledge_bp=10000, collab_bp=10000, tasks=tasks)
    reduced = [
        dict(row, minutes=task["minutes"])
        for row, task in zip(rows, tasks, strict=True)
    ]
    work = ap_capacity.allocate("lean", project, 0, list(opening) + reduced)
    work.update(
        backlog_count=len(work["remaining"]), completed_count=len(work["completed"])
    )
    report = dict(period=t, version=7, people=people, rows=reduced, workforce=work)
    return dict(firm="F-1", round=t, payables=report)


def test_exception_after_thousandth_invoice_is_counted():
    docs = [_row(1, i) for i in range(1, 1001)] + [_row(1, 1001, "Price")]
    record = _close(1, docs)
    data = work_analysis.history([record], "F-1")
    assert len(data["work_tasks"]) == 1001
    assert all(
        tuple(row) == work_analysis.COLUMNS[k]
        for k, rows in data.items()
        for row in rows
    )
    assert data["work_tasks"][-1]["invoice_id"] == "INV_F_1_01_1001"
    routine, exception = data["productivity"]
    assert (
        routine["arrivals"]
        == routine["completions"]
        == routine["worked_minutes"]
        == 1000
    )
    assert exception["department"] == "Purchasing"
    assert exception["kind"] == "Price"
    assert exception["arrivals"] == exception["completions"] == 1
    assert exception["worked_minutes"] == 31 and exception["saved_minutes"] == 16
    assert (
        sum(g["worked_minutes"] for g in data["productivity"])
        == record["payables"]["workforce"]["processing_minutes"]
    )


@pytest.fixture
def records():
    first = _close(1, [_row(1, 1, "Quantity"), _row(1, 2, "Price")], project=1908)
    second = _close(
        2,
        [_row(2, 1, "Price")],
        first["payables"]["workforce"]["remaining"],
        access="offline",
    )
    return [first, second]


def test_carried_work_uses_original_access_and_never_repeats_savings(records):
    frozen = deepcopy(records)
    data = work_analysis.history(records, "F-1")
    first, waiting, carry, old_price, new_price = data["work_tasks"]
    assert first["worked_minutes"] == 12 and first["remaining_minutes"] == 19
    assert waiting["worked_minutes"] == 0 and waiting["remaining_minutes"] == 31
    assert carry["source_period"] == 1 and carry["period"] == 2
    assert carry["minutes"] == carry["worked_minutes"] == 19
    assert old_price["access"] == "shared" and old_price["source"] == "Price guide"
    assert (
        new_price["access"] == "offline" and new_price["source"] == "Guide unavailable"
    )
    assert new_price["worked_minutes"] == 39
    assert carry["saved_minutes"] == old_price["saved_minutes"] == 0
    assert sum(x["saved_minutes"] for x in data["productivity"]) == 40
    for group in data["productivity"]:
        assert (
            group["opening_count"] + group["arrivals"]
            == group["completions"] + group["backlog_count"]
        )
        assert (
            group["opening_minutes"] + group["base_minutes"] - group["saved_minutes"]
            == group["worked_minutes"] + group["backlog_minutes"]
        )
    assert records == frozen
    assert work_analysis.history(records[:1], "F-1")["work_tasks"] == [first, waiting]


def test_empty_and_different_verification_paths():
    assert work_analysis.history([], "F-1") == {"work_tasks": [], "productivity": []}
    docs = [
        dict(
            _row(1, 1),
            reason="Receipt unavailable",
            first=False,
            cleared=False,
            minutes=13,
        ),
        dict(
            _row(1, 2, "Price"),
            actor="AI",
            cleared=True,
            reason="Within policy",
            minutes=46,
        ),
        dict(_row(1, 3, "Quantity"), extra=10, interruption="failed", minutes=57),
    ]
    result = work_analysis.history([_close(1, docs)], "F-1")
    assert [r["worked_minutes"] for r in result["work_tasks"]] == [5, 30, 41]
    assert result["work_tasks"][0]["kind"] == "Missing receipt"


@pytest.mark.parametrize(
    "fault",
    [
        "team",
        "period",
        "duplicate",
        "order",
        "effort",
        "saved",
        "processing",
        "remaining",
        "completed",
        "count",
        "missing",
        "access",
    ],
)
def test_inconsistent_evidence_is_rejected(records, fault):
    p = records[0]["payables"]
    tasks = p["people"]["tasks"]
    w = p["workforce"]
    if fault == "team":
        records[0]["firm"] = "F-2"
    elif fault == "period":
        p["version"] = 6
    elif fault == "duplicate":
        tasks[1] = deepcopy(tasks[0])
        p["rows"][1] = deepcopy(p["rows"][0])
    elif fault == "order":
        tasks.reverse()
    elif fault == "effort":
        tasks[0]["base_minutes"] += 1
        tasks[0]["minutes"] += 1
        p["rows"][0]["minutes"] += 1
    elif fault == "saved":
        tasks[0]["saved_minutes"] += 1
    elif fault == "processing":
        w["processing_minutes"] += 1
    elif fault == "remaining":
        w["remaining"].reverse()
    elif fault == "completed":
        w["completed"].append(tasks[1]["ref"])
    elif fault == "count":
        w["backlog_count"] -= 1
    elif fault == "missing":
        tasks.pop()
    else:
        p["people"]["access"] = "offline"
    with pytest.raises(ValueError):
        work_analysis.history(records, "F-1")
