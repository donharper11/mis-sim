"""Allocate a quarter of Finance labor in the credit pilot.

All work uses whole minutes. Money is in USD cents. The caller owns the
journal and carries unfinished work into the next quarter.
"""

from app.transformation import payables


def settings() -> dict[str, dict[str, int]]:
    """Return fresh policy data. The limit is the overtime ceiling in minutes."""
    return {
        "standard": dict(regular=1920, limit=480, staff_cost=0),
        "lean": dict(regular=1920, limit=0, staff_cost=0),
        "support": dict(regular=2880, limit=480, staff_cost=80_000),
    }


def allocate(
    policy: str, project_minutes: int, retry_minutes: int, tasks: list[dict]
) -> dict:
    """Reserve project time, then recover receipts, then verify invoices in FIFO order.

    Project work must fit this quarter. The result's retry_minutes counts only
    recovery work actually done. Carry retry_remaining separately from the
    invoice backlog. A partial verification keeps its position in the queue.
    """
    policies = settings()
    if not isinstance(policy, str) or policy not in policies:
        raise ValueError("Unknown Finance staffing policy")
    if any(type(m) is not int or m < 0 for m in (project_minutes, retry_minutes)):
        raise ValueError(
            "Project and recovery minutes must be nonnegative whole numbers"
        )
    if not isinstance(tasks, list):
        raise ValueError("Expected an ordered list of verification tasks")

    plan = policies[policy]
    available = plan["regular"] + plan["limit"]
    if project_minutes > available:
        raise ValueError("Project work exceeds this quarter's Finance capacity")

    recovered = min(retry_minutes, available - project_minutes)
    verification_budget = available - project_minutes - recovered
    processing = 0
    seen = set()
    completed = []
    remaining = []
    for task in tasks:
        if not isinstance(task, dict):
            raise ValueError("Invalid verification task")
        ref = task.get("ref")
        minutes = task.get("minutes")
        if not isinstance(ref, str) or not ref or ref.strip() != ref or ref in seen:
            raise ValueError("Expected a unique invoice reference")
        if type(minutes) is not int or minutes <= 0:
            raise ValueError("Verification minutes must be positive whole numbers")
        seen.add(ref)
        work = min(minutes, verification_budget - processing)
        processing += work
        if work == minutes:
            completed.append(ref)
        else:
            remaining.append(dict(ref=ref, minutes=minutes - work))

    used = project_minutes + recovered + processing
    overtime = max(0, used - plan["regular"])
    return dict(
        **plan,
        available=available,
        used=used,
        project_minutes=project_minutes,
        retry_minutes=recovered,
        retry_remaining=retry_minutes - recovered,
        processing_minutes=processing,
        overtime_minutes=overtime,
        overtime_cents=overtime * payables.OVERTIME_CENTS,
        completed=completed,
        remaining=remaining,
        backlog_minutes=sum(item["minutes"] for item in remaining),
    )
