"""Trace invoice verification effort through every closed quarter.

A task retains its original guide and handoff channel while waiting. Credit the
reduction in required work once, on arrival, and count actual staff minutes in
the quarter they are worked.
"""

import re

from . import payables, periods, team_tasks

COLUMNS = {
    "work_tasks": (
        "period",
        "source_period",
        "invoice_id",
        "department",
        "kind",
        "access",
        "source",
        "channel",
        "base_minutes",
        "search_minutes",
        "handoff_minutes",
        "saved_minutes",
        "minutes",
        "worked_minutes",
        "remaining_minutes",
        "completed",
    ),
    "productivity": (
        "period",
        "department",
        "kind",
        "arrivals",
        "opening_count",
        "opening_minutes",
        "base_minutes",
        "saved_minutes",
        "worked_minutes",
        "completions",
        "backlog_count",
        "backlog_minutes",
    ),
}


def _arrivals(report, team_key):
    period, people = report["period"], report["people"]
    prefix = re.compile(re.escape(team_key) + f"-{periods.code(period)}-[0-9]{{3,}}")
    access = people["access"]
    knowledge, collaboration = people["knowledge_bp"], people["collab_bp"]
    if access not in team_tasks.ACCESS or any(
        type(x) is not int or not 0 <= x <= 10_000 for x in (knowledge, collaboration)
    ):
        raise ValueError("Invalid work settings")
    seen = set()
    for row, saved in zip(report["rows"], people["tasks"], strict=True):
        ref = row["ref"]
        if not prefix.fullmatch(ref) or ref in seen:
            raise ValueError("Invalid or duplicate task reference")
        seen.add(ref)
        # Recover the pre-guide time from the original AP decision and receipt path.
        extra = row.get("extra", 0)
        if type(extra) is not int or extra < 0:
            raise ValueError("Invalid delivery effort")
        task = team_tasks.task(
            dict(row, minutes=payables.effort(row)), knowledge, collaboration, access
        )
        if (
            task != saved
            or any(type(v) is not type(saved[k]) for k, v in task.items())
            or type(row["minutes"]) is not int
            or task["minutes"] != row["minutes"]
            or task["minutes"] <= 0
        ):
            raise ValueError("Unreconciled task evidence")
        yield period, access, task, task["minutes"]


def _summarize(rows):
    groups = {}
    for row in rows:
        key = row["department"], row["kind"]
        if key not in groups:
            groups[key] = dict(
                period=row["period"],
                department=row["department"],
                kind=row["kind"],
                arrivals=0,
                opening_count=0,
                opening_minutes=0,
                base_minutes=0,
                saved_minutes=0,
                worked_minutes=0,
                completions=0,
                backlog_count=0,
                backlog_minutes=0,
            )
        group = groups[key]
        if row["source_period"] == row["period"]:
            group["arrivals"] += 1
        else:
            group["opening_count"] += 1
            group["opening_minutes"] += row["minutes"]
        for field in ("base_minutes", "saved_minutes", "worked_minutes"):
            group[field] += row[field]
        group["completions"] += row["completed"]
        group["backlog_count"] += 1 - row["completed"]
        group["backlog_minutes"] += row["remaining_minutes"]
    return groups.values()


def _quarter(report, queue):
    from .company_history import _document

    period, work = report["period"], report["workforce"]
    budget = work["processing_minutes"]
    if type(budget) is not int or budget < 0:
        raise ValueError("Invalid processing time")
    rows, carry, completed, remaining = [], [], [], []
    for origin, access, task, minutes in queue:
        worked = min(budget, minutes)
        budget -= worked
        left = minutes - worked
        ref = task["ref"]
        if left:
            carry.append((origin, access, task, left))
            remaining.append(dict(ref=ref, minutes=left))
        else:
            completed.append(ref)
        new = origin == period
        rows.append(
            dict(
                period=period,
                source_period=origin,
                invoice_id=_document("INV-" + ref),
                department=task["department"],
                kind=task["kind"],
                access=access,
                source=task["source"],
                channel=task["channel"],
                base_minutes=task["base_minutes"] if new else 0,
                search_minutes=task["search_minutes"] if new else 0,
                handoff_minutes=task["handoff_minutes"] if new else 0,
                saved_minutes=task["saved_minutes"] if new else 0,
                minutes=minutes,
                worked_minutes=worked,
                remaining_minutes=left,
                completed=int(not left),
            )
        )
    if (
        budget
        or completed != work["completed"]
        or remaining != work["remaining"]
        or len(completed) != work["completed_count"]
        or len(carry) != work["backlog_count"]
        or sum(x["minutes"] for x in remaining) != work["backlog_minutes"]
    ):
        raise ValueError("Task history differs from Finance processing or backlog")
    return rows, carry


def history(records, team_key):
    """Return the full team prefix. Never sample exceptions or mutate stored evidence."""
    tasks, productivity, queue = [], [], []
    try:
        for t, record in enumerate(records, periods.start(records)):
            report = record["payables"]
            if (
                record["firm"],
                record["round"],
                report["period"],
                report["version"],
            ) != (team_key, t, t, 7):
                raise ValueError("Unexpected team, period or work profile")
            queue.extend(_arrivals(report, team_key))
            rows, queue = _quarter(report, queue)
            tasks.extend(rows)
            productivity.extend(_summarize(rows))
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Malformed work history") from exc
    return dict(work_tasks=tasks, productivity=productivity)
