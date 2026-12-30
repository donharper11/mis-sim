"""Link adopted systems to exception work before allocating Finance time."""

from . import team_tasks, implementation
from .invoice_register import SCALE

ACCESS = team_tasks.ACCESS
COLUMNS = (
    "period",
    "access",
    "knowledge_bp",
    "collab_bp",
    "saved_minutes",
    "labor_cents",
    "per_hour",
    "labor_per_invoice_cents",
    "completed_count",
    "backlog_count",
    "processing_minutes",
    "used_minutes",
)


def view(firm, t, commands):
    live = {o.key for o in firm.live_options(t) if o.key in ("knowledge", "collab") and implementation.allowed(firm.register, o.key, None)}
    return dict(
        access=next(
            (c["choice"] for c in commands if c["op"] == "model_guide_access"),
            firm.register["guide_access"],
        ),
        knowledge_live="knowledge" in live,
        collab_live="collab" in live,
    )


def strengths(caps, sources, live):
    def level(key, cap):
        if key not in live or sources.get(cap) != key:
            return 0
        return round(caps.get(cap, 0) * 10000)

    return dict(
        knowledge_bp=level("knowledge", "knowledge_mgmt"),
        collab_bp=level("collab", "enterprise_collaboration"),
    )


def prepare(team, report, caps, sources):
    live = {o.key for o in team.live_options(report["period"])}
    settings = dict(
        access=team.register["guide_access"], **strengths(caps, sources, live)
    )
    tasks = []
    for row in report["rows"]:
        item = team_tasks.task(row, **settings)
        row["minutes"] = item["minutes"]
        tasks.append(item)
    report["people"] = dict(**settings, tasks=tasks)


def metrics(report):
    w = report["workforce"]
    labor = w["overtime_cents"] + w["staff_cost"]
    count = w["completed_count"]
    processing = w["processing_minutes"]
    return dict(
        saved_minutes=sum(x["saved_minutes"] for x in report["people"]["tasks"]),
        labor_cents=labor,
        per_hour=round(count * 60 / processing, 3) if processing else None,
        labor_per_invoice_cents=(labor + count // 2) // count if count else None,
    )


def finish(report):
    report["version"] = 7
    report["people"].update(metrics(report))


def summaries(records):
    result = []
    for r in records:
        p = r["payables"]
        info = p["people"]
        w = p["workforce"]
        expected = {
            **strengths(r["capabilities"], r["cap_sources"], r["live_option_costs"]),
            **metrics(p),
        }
        if any(info[key] != value for key, value in expected.items()):
            raise ValueError("Finance productivity differs from work or adoption")
        for category, amount in (
            ("ap_staff", w["staff_cost"]),
            ("ap_overtime", w["overtime_cents"]),
        ):
            postings = [e for e in r["ledger_entries"] if e["category"] == category]
            if len(postings) != int(bool(amount)) or any(
                round(-e["cash_effect"] * SCALE) != amount
                or len(e["lines"]) != 2
                or {k: round(v * SCALE) for k, v in e["lines"]}
                != {"cash": -amount, "unit_run_cost": amount}
                for e in postings
            ):
                raise ValueError("Finance labor cost differs from journal")
        result.append(
            dict(
                period=p["period"],
                access=info["access"],
                **expected,
                completed_count=w["completed_count"],
                backlog_count=w["backlog_count"],
                processing_minutes=w["processing_minutes"],
                used_minutes=w["used"],
            )
        )
    return result
