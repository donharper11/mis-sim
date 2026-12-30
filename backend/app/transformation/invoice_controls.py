"""Invoice controls for the opt-in v9 scorecard."""

COLUMNS = tuple(
    "clean straight exceptions detected approvals incorrect manual_minutes required_minutes straight_rate detection_rate error_rate efficiency score first_pass".split()
)
LABEL = (
    "Transactions",
    "Clean automation carries 40 weight points, detection 8 per discrepancy up to 40, and time saved 20. Divide by available weight.",
    "Invoices, receipts and Finance workload",
)


def classify(x):
    issue = x["received"] != x["billed"] or x["accepted"] != x["amount"]
    approved = x["cleared"] and x["actor"] in ("ERP", "AI")
    visible = (
        x["online"]
        and x["reason"] != "Receipt unavailable"
        and (x["received"] != x["billed"] or x["observed"] != x["amount"])
    )
    detected = issue and visible and not x["cleared"]
    return issue, approved, detected


def measure(report, previous):
    """Return the grade inputs, earned weight and available weight.

    Finance spends 15 minutes manually or one minute on a straight pass.
    A real discrepancy adds 12 review and 20 correction minutes to either
    benchmark. Count effort on arrival, even if a short-staffed team defers it.
    """
    rows = report["rows"]
    clean = straight = detected = approvals = incorrect = 0
    for x in rows:
        issue, approved, found = classify(x)
        if x["manual"] != (47 if issue else 15):
            raise ValueError("Incorrect manual invoice benchmark")
        clean += not issue
        straight += approved and not issue
        detected += found
        approvals += approved
        incorrect += issue and approved
    exceptions = len(rows) - clean
    manual = sum(x["manual"] for x in rows)
    required = sum(x["minutes"] for x in rows) + report["delivery"]["retry_minutes"]
    automation = straight / clean if clean else None
    detection = detected / exceptions if exceptions else None
    efficiency = (
        min(1, max(0, (manual - required) / (14 * len(rows)))) if rows else None
    )
    parts = [
        (w, r)
        for w, r in (
            (40, automation),
            (8 * min(5, exceptions), detection),
            (20, efficiency),
        )
        if r is not None
    ]
    n = sum(w * r for w, r in parts)
    d = sum(w for w, r in parts)
    controls = dict(
        clean=clean,
        straight=straight,
        exceptions=exceptions,
        detected=detected,
        approvals=approvals,
        incorrect=incorrect,
        manual_minutes=manual,
        required_minutes=required,
        straight_rate=automation,
        detection_rate=detection,
        error_rate=incorrect / approvals if approvals else None,
        efficiency=efficiency,
        score=n / d if d else previous,
        first_pass=report["rate"],
    )
    return controls, n, d


def observe(report, previous):
    controls, n, d = measure(report, previous)
    details = []
    for x in report["rows"]:
        issue, approved, found = classify(x)
        outcome = (
            (
                "Incorrect approval"
                if approved
                else "Discrepancy detected"
                if found
                else "Unconfirmed discrepancy"
            )
            if issue
            else ("Automated correctly" if approved else "Manual or referred")
        )
        details.append(
            {
                "Invoice": "INV_" + x["ref"].replace("_", "%5F").replace("-", "_"),
                "Decision by": x["actor"],
                "Result": outcome,
                "Reason": x["reason"],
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
            "Automated correctly": controls["straight"],
            "Clean automation rate": percent(controls["straight_rate"]),
            "Discrepancies": controls["exceptions"],
            "Detected": controls["detected"],
            "Detection rate": percent(controls["detection_rate"]),
            "Avoidable minutes saved": percent(controls["efficiency"]),
            "Incorrect automated approvals": controls["incorrect"],
            "Automated approvals": controls["approvals"],
            "Approval error rate": percent(controls["error_rate"]),
            "Manual minutes": controls["manual_minutes"],
            "Required minutes": controls["required_minutes"],
            "First-pass match": percent(controls["first_pass"]),
            "Weights (automation / detection / time)": f"{40 if controls['clean'] else 0} / {8*min(5,controls['exceptions'])} / {20 if d else 0}",
            "Combined score": percent(controls["score"]),
        },
    )
    return dict(
        value=controls["score"],
        numerator=n,
        denominator=d,
        status="Current quarter"
        if d
        else "No invoices. Previous index retained (opening 50%).",
        details=details,
        controls=controls,
    )
