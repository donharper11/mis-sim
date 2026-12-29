"""Finance exception work already included in payables.process.

A discrepancy takes precedence over a missing receipt. Allocate only the
20-minute correction or the 12-minute review, never both. Four minutes of
that work always remain for verification. Leave unrelated charges intact.
"""

ACCESS = ("shared", "limited", "offline")


def _validate(row, knowledge_bp, collab_bp, access):
    if access not in ACCESS or any(
        type(bp) is not int or not 0 <= bp <= 10000 for bp in (knowledge_bp, collab_bp)
    ):
        raise ValueError("Invalid guide access or effective adoption")
    if (
        not isinstance(row, dict)
        or not isinstance(row.get("ref"), str)
        or not row["ref"].strip()
        or type(row.get("minutes")) is not int
        or row["minutes"] < 1
        or row.get("actor") not in ("Finance", "ERP", "AI")
        or row.get("issue") not in ("", "Quantity", "Price")
        or type(row.get("cleared")) is not bool
        or type(row.get("first")) is not bool
        or row["first"] != (row["cleared"] and not row["issue"])
        or not isinstance(row.get("reason"), str)
        or not row["reason"].strip()
    ):
        raise ValueError("Invalid invoice task")
    interruption = row.get("interruption")
    if interruption is not None and (
        not isinstance(interruption, str) or not interruption.strip()
    ):
        raise ValueError("Invalid receipt interruption")
    if row["cleared"] and (interruption or row["reason"] == "Receipt unavailable"):
        raise ValueError("An unavailable receipt cannot clear")


def _saved(minutes, adoption_bp):
    return (minutes * adoption_bp + 5000) // 10000


def task(row, knowledge_bp, collab_bp, access):
    """Return actual lookup and handoff time and savings against original minutes."""
    _validate(row, knowledge_bp, collab_bp, access)
    base = row["minutes"]
    kind = row["issue"]
    if not kind:
        # An AI service outage alone does not disconnect the warehouse.
        missing = row["reason"] == "Receipt unavailable" or row.get(
            "interruption"
        ) not in (None, "ai_invoice")
        kind = "Missing receipt" if missing else "Routine"

    search = handoff = saved = 0
    department = "Finance"
    source = channel = "None"
    if kind != "Routine":
        price = kind == "Price"
        department = "Purchasing" if price else "Warehouse"
        embedded = 20 if row["issue"] else 12
        if base <= embedded:
            raise ValueError("Invoice minutes do not cover exception work")
        component = (embedded - 4) // 2
        allowed = access == "shared" or (access == "limited" and not price)
        if not allowed:
            source = "Guide unavailable"
        elif not knowledge_bp:
            source = "Manual lookup"
        else:
            source = "Price guide" if price else "Quantity guide"
        channel = "Shared workspace" if collab_bp else "Manual handoff"
        search = component - _saved(component, knowledge_bp if allowed else 0)
        handoff = component - _saved(component, collab_bp)
        saved = 2 * component - search - handoff

    return dict(
        ref=row["ref"],
        kind=kind,
        department=department,
        base_minutes=base,
        search_minutes=search,
        handoff_minutes=handoff,
        saved_minutes=saved,
        minutes=base - saved,
        source=source,
        channel=channel,
    )
