"""Audience coverage, change capacity and invoice control evidence for Quellis v8."""

from math import isfinite

from . import operations, payables as ap, productivity, training_audience


def _coverage(pack, firm, t):
    """Use the largest trained audience within a unit, assuming trainees overlap."""
    best = {key: (0.0, "None") for key in pack["unit_groups"]}

    def offer(unit, share, system):
        if not 0 <= share <= 1:
            raise ValueError("Invalid training share")
        if share > best[unit][0]:
            best[unit] = (share, system)

    targets = firm.train_existing_targets
    for key in sorted(targets):
        for unit in pack["baseline_targets"].get(key, ()):
            offer(unit, targets[key], key.replace("_", " ").capitalize())
    for opt in sorted(firm.live_options(t), key=lambda opt: opt.key):
        if pack.get(operations.SETTING) == operations.CONTROL_PROFILE:
            share = opt.licences * training_audience.effective_share(opt, targets)
        else:
            rollout = 0 if opt.rollout == "none" else opt.train * opt.licences
            retrained = min(opt.licences, targets.get(opt.key, 0))
            share = max(rollout, retrained)
        for unit, scope in opt.unit_scope.items():
            if scope > 0:
                offer(unit, share, pack["options"][opt.key]["name"])
    return best


def _training(pack, firm, units, t, total):
    if pack.get(operations.TRAINED_USE):
        from .trained_use import measure

        return measure(pack, firm, units, t)
    coverage = _coverage(pack, firm, t)
    training_rows = []
    trained = 0
    for key, group in pack["unit_groups"].items():
        users = group["users"]
        share, system = coverage[key]
        trained += users * share
        training_rows.append(
            {
                "Unit": group["name"],
                "Users": users,
                "System with greatest reach": system,
                "Coverage (%)": round(100 * share, 2),
                "Estimated users trained": round(users * share, 3),
            }
        )
    return dict(
        value=trained / total,
        numerator=trained,
        denominator=total,
        status="Estimated users trained on live systems. Within each unit only the largest covered audience counts.",
        details=training_rows,
    )


def _workload(report):
    w = report["workforce"]
    worked = w["processing_minutes"] + w["retry_minutes"]
    pending = w["backlog_minutes"] + w["retry_remaining"]
    if (
        worked + w["project_minutes"] != w["used"]
        or len(w["remaining"]) != w["backlog_count"]
        or sum(x["minutes"] for x in w["remaining"]) != w["backlog_minutes"]
        or len(w["completed"]) != w["completed_count"]
        or min(worked, pending) < 0
    ):
        raise ValueError("Finance workload differs from queue")
    metrics = productivity.metrics(report)
    if any(report["people"][k] != v for k, v in metrics.items()):
        raise ValueError("Finance productivity differs from work")
    completed_share = worked / (worked + pending) if worked + pending else 1.0
    return completed_share, {
        "Verification minutes": w["processing_minutes"],
        "Recovery minutes": w["retry_minutes"],
        "Unfinished minutes": pending,
        "Finance work completed (%)": round(100 * completed_share, 2)
        if worked + pending
        else None,
        "Waiting invoices": w["backlog_count"],
        "Completed invoices": w["completed_count"],
        "Invoices per verification hour": metrics["per_hour"],
        "Minutes saved on new invoices": metrics["saved_minutes"],
    }


def _matching(firm, report, t, controls=False):
    matched = discrepancies = reviews = approvals = reversals = incorrect = 0
    rows = report["rows"]
    ai_rows = []
    refs = set()
    for row in rows:
        ref = row["ref"]
        if ref in refs:
            raise ValueError("Duplicate AP invoice")
        refs.add(ref)
        clean = row["received"] == row["billed"] and row["accepted"] == row["amount"]
        correct = row["cleared"] and clean
        if type(row["cleared"]) is not bool or row["first"] is not correct:
            raise ValueError("Incorrect first-pass classification")
        matched += correct
        discrepancies += not clean
        if row["actor"] == "AI":
            reviews += 1
            cutoff = (ap.CONTROL_POLICIES if controls else ap.POLICIES)[
                report["policy"]
            ]
            if row["cleared"] != (cutoff is not None and row["confidence"] >= cutoff):
                raise ValueError("AI approval conflicts with policy")
            ai_rows.append(
                {
                    "Invoice": "INV_" + ref.replace("_", "%5F").replace("-", "_"),
                    "Confidence": row["confidence"],
                    "Outcome": (
                        (
                            "Incorrect approval reversed"
                            if row.get("verified", True)
                            else "Incorrect approval awaiting verification"
                        )
                        if not clean
                        else "Correct approval"
                    )
                    if row["cleared"]
                    else "Referred to Finance",
                    "Discrepancy": "Quantity"
                    if row["received"] != row["billed"]
                    else ("Price" if not clean else "None"),
                    "Received units": row["received"] / 1000,
                    "Billed units": row["billed"] / 1000,
                    "Approved receipt value (USD)": row["accepted"] / 100,
                    "Invoice amount (USD)": row["amount"] / 100,
                }
            )
            approvals += row["cleared"]
            incorrect += row["cleared"] and not clean
            reversals += row["cleared"] and not clean and row.get("verified", True)
    n = len(rows)
    rate = matched / n if n else firm.ap_last_rate
    if (
        report["matched"] != matched
        or report["rate"] != (rate if n else None)
        or not 0 <= rate <= 1
    ):
        raise ValueError("Unreconciled AP match rate")
    status = (
        "Correct first passes divided by new invoices. Reversals earn no match credit."
    )
    if not n:
        status = "No new invoices. " + (
            "Opening rate retained." if t == 1 else "Prior rate carried forward."
        )

    def points(floor):
        return round(3 * max(0, min(1, (rate - floor) / (0.97 - floor))), 4)

    details = [
        {
            "Approval policy": {
                "review": "Human sign-off",
                "strict": "Strict",
                "delegated": "Delegated",
            }[report["policy"]],
            "Discrepancies": discrepancies,
            "AI reviews": reviews,
            "AI approvals": approvals,
            "Incorrect approvals reversed": reversals,
            "AI approval error (%)": round(100 * incorrect / approvals, 2)
            if approvals
            else None,
            "Firm points at 60% floor": points(0.60),
            "Trial points at 50% floor": points(0.50),
        }
    ]
    details.extend(
        sorted(
            ai_rows, key=lambda item: item["Outcome"] != "Incorrect approval reversed"
        )
    )
    return dict(
        value=rate, numerator=matched, denominator=n, status=status, details=details
    )


def observe(pack, firm, units, payables, t):
    """Return unscaled fractions with their evidence, without changing simulation state."""
    groups = pack["unit_groups"]
    if (
        payables["version"] != 7
        or payables["period"] != t
        or groups.keys() != units.keys()
    ):
        raise ValueError("Unexpected invoice period, profile or business units")
    served, work = _workload(payables)
    total = health = 0
    health_rows = []
    for key, group in groups.items():
        unit = units[key]
        users = group["users"]
        load, capacity = unit["change_load"], unit["change_capacity"]
        if (
            users != unit["users"]
            or users < 0
            or not isfinite(load)
            or not isfinite(capacity)
            or min(load, capacity) < 0
        ):
            raise ValueError("Invalid unit population or change capacity")
        total += users
        readiness = capacity / (capacity + load) if load else 1.0
        if key == "finance":
            readiness *= served
        health += users * readiness
        health_rows.append(
            {
                "Unit": group["name"],
                "Users": users,
                "Change load": round(load, 3),
                "Change capacity": round(capacity, 3),
                "Change health (%)": round(100 * readiness, 2),
                **(work if key == "finance" else {}),
            }
        )
    if not total:
        raise ValueError("Missing employee population")
    return dict(
        trained=_training(pack, firm, units, t, total),
        change_health=dict(
            value=health / total,
            numerator=health,
            denominator=total,
            status="User-weighted change capacity relative to capacity plus rollout load. Unfinished invoice work reduces Finance readiness.",
            details=health_rows,
        ),
        ap_match=_matching(
            firm,
            payables,
            t,
            pack.get(operations.SETTING) == operations.CONTROL_PROFILE,
        ),
    )
