"""Invoice decisions on arrival and dated Finance completions for v9."""

COLUMNS = tuple(
    "clean straight exceptions detected approvals incorrect manual_minutes required_minutes "
    "straight_rate detection_rate error_rate efficiency score first_pass automated automation_rate "
    "safe volume safety_rate pending_incorrect reversed late_detected".split()
)
LABEL = (
    "Transactions",
    "40% correct automation this quarter, 40% safe handling to date, 20% avoidable minutes saved this quarter.",
    "Invoices, receipts and completed Finance work",
)


def classify(x):
    issue = x["received"] != x["billed"] or x["accepted"] != x["amount"]
    approved = x["cleared"] and x["actor"] in ("ERP", "AI")
    visible = (
        x["online"]
        and x["reason"] != "Receipt unavailable"
        and (x["received"] != x["billed"] or x["observed"] != x["amount"])
    )
    # Human sign-off and missing data route work to Finance without diagnosing it.
    flag = (
        issue
        and visible
        and not x["cleared"]
        and x["actor"] in ("ERP", "AI")
        and x["reason"] != "Human sign-off required"
    )
    return issue, approved, flag


def completions(report, history):
    """Find the original invoice for each old task completed in this close."""
    if "workforce" not in report:
        return []
    current = {x["ref"] for x in report["rows"]}
    done = report["workforce"]["completed"]
    if (
        len(done) != len(set(done))
        or done != report["credit"]["recognized_refs"]
        or {x["ref"] for x in report["rows"] if x["verified"]}
        != current.intersection(done)
    ):
        raise ValueError("Unreconciled Finance completions")
    older = set(done) - current
    if not older:
        return []
    if not history or not older.issubset(
        {x["ref"] for x in history[-1]["payables"]["workforce"]["remaining"]}
    ):
        raise ValueError("Finance completion has no opening task")
    carried = [
        x
        for rec in history
        for x in rec["payables"]["rows"]
        if x["ref"] in older and not x["verified"]
    ]
    if len(carried) != len(older):
        raise ValueError("Missing original invoice for completed task")
    return carried


def measure(report, previous, history=()):
    """Measure arrival effort once and credit a safe outcome once per document."""
    rows = report["rows"]
    last = (
        history[-1]["payables"]["controls"]
        if history and report.get("period") != 1
        else {}
    )
    safe = last.get("safe", 0)
    volume = last.get("volume", 0) + len(rows)
    clean = straight = detected = approvals = incorrect = 0
    automated = pending = reversals = late = 0
    for x in rows:
        issue, approved, flag = classify(x)
        if x["manual"] != (47 if issue else 15):
            raise ValueError("Incorrect manual invoice benchmark")
        verified = x["verified"]
        wrong = issue and approved
        automatic = flag or (approved and not issue)
        clean += not issue
        straight += approved and not issue
        detected += issue and not wrong and (flag or verified)
        approvals += approved
        automated += automatic
        incorrect += wrong
        pending += wrong and not verified
        reversals += wrong and verified
        safe += automatic or (verified and not wrong)
    inherited = (
        {
            x["ref"]
            for rec in history
            if rec.get("round", 1) <= 0
            for x in rec["payables"]["rows"]
        }
        if report.get("period", 1) > 0
        else set()
    )
    for x in completions(report, history):
        if x["ref"] in inherited:
            continue
        issue, approved, flag = classify(x)
        if issue and approved:
            reversals += 1
        elif not approved and not flag:
            safe += 1
            late += issue
    if not 0 <= safe <= volume:
        raise ValueError("Invalid cumulative AP controls")
    exceptions = len(rows) - clean
    manual = sum(x["manual"] for x in rows)
    required = sum(x["minutes"] for x in rows) + report["delivery"]["retry_minutes"]
    # A true discrepancy adds 32 minutes to both manual and automated benchmarks.
    efficiency = (
        min(1, max(0, (manual - required) / (14 * len(rows))))
        if rows
        else last.get("efficiency")
    )
    automation = automated / len(rows) if rows else last.get("automation_rate")
    safety = safe / volume if volume else None
    d = 100 if volume else 0
    n = 40 * automation + 40 * safety + 20 * efficiency if volume else 0
    metrics = dict(
        clean=clean,
        straight=straight,
        exceptions=exceptions,
        detected=detected,
        approvals=approvals,
        incorrect=incorrect,
        manual_minutes=manual,
        required_minutes=required,
        straight_rate=straight / clean if clean else None,
        detection_rate=detected / exceptions if exceptions else None,
        error_rate=incorrect / approvals if approvals else None,
        efficiency=efficiency,
        score=n / d if d else previous,
        first_pass=report["rate"],
        automated=automated,
        automation_rate=automation,
        safe=safe,
        volume=volume,
        safety_rate=safety,
        pending_incorrect=pending,
        reversed=reversals,
        late_detected=late,
    )
    return metrics, n, d


def observe(report, previous, history=()):
    controls, n, d = measure(report, previous, history)
    details = []
    for index, x in enumerate([*report["rows"], *completions(report, history)]):
        issue, approved, flag = classify(x)
        carried = index >= len(report["rows"])
        if issue and approved:
            outcome = "Incorrect approval"
        elif flag:
            outcome = "Discrepancy flagged automatically"
        elif approved:
            outcome = "Automated correctly"
        elif not x["verified"] and not carried:
            outcome = "Awaiting Finance verification"
        else:
            outcome = (
                "Discrepancy detected by Finance" if issue else "Verified by Finance"
            )
        details.append(
            {
                "Invoice": "INV_" + x["ref"].replace("_", "%5F").replace("-", "_"),
                "Decision by": x["actor"],
                "Result": outcome,
                "Reason": x["reason"],
                "Finance status": "Reversed"
                if issue and approved and (carried or x["verified"])
                else "Verified"
                if carried or x["verified"]
                else "Queued",
                "Period activity": "Earlier invoice completed"
                if carried
                else "New invoice",
                "Confidence": x["confidence"] if x["confidence"] is not None else "N/A",
                "Received units": x["received"] / 1000,
                "Billed units": x["billed"] / 1000,
                "Accepted USD": x["accepted"] / 100,
                "Invoiced USD": x["amount"] / 100,
                "Minutes": x["minutes"],
            }
        )
    details.sort(key=lambda x: x["Result"] != "Incorrect approval")

    def percent(rate):
        return "No cases" if rate is None else f"{rate:.1%}"

    details.insert(
        0,
        {
            "Clean invoices": controls["clean"],
            "Clean invoices automated": controls["straight"],
            "Discrepancies": controls["exceptions"],
            "Detected on new invoices": controls["detected"],
            "Earlier discrepancies detected now": controls["late_detected"],
            "Incorrect automated approvals": controls["incorrect"],
            "Awaiting reversal on new invoices": controls["pending_incorrect"],
            "Reversals completed": controls["reversed"],
            "Automated approvals": controls["approvals"],
            "Approval error rate": percent(controls["error_rate"]),
            "Manual minutes": controls["manual_minutes"],
            "Required minutes": controls["required_minutes"],
            "First-pass match": percent(controls["first_pass"]),
            "Correct automation (40%)": percent(controls["automation_rate"]),
            "Safe to date": controls["safe"],
            "Invoices to date": controls["volume"],
            "Safe handling (40%)": percent(controls["safety_rate"]),
            "Avoidable minutes saved (20%)": percent(controls["efficiency"]),
            "Combined score": percent(controls["score"]),
        },
    )
    status = (
        "Current quarter and cumulative controls"
        if report["rows"]
        else (
            "No new invoices. Automation and time retained, safety includes completed work."
            if d
            else "No invoices yet. Opening index retained."
        )
    )
    return dict(
        value=controls["score"],
        numerator=n,
        denominator=d,
        status=status,
        details=details,
        controls=controls,
    )
