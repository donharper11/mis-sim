"""Compare the common experimental score with the official index on frozen decisions."""

from collections import defaultdict
from statistics import mean
from math import isclose
from scripts.w22g import comparisons, pair, STRATEGY, APPS, ST, PAIRS
from scripts.w22h_trials import baseline, g
from scripts.w22_results import read
from scripts.w22g import publish as workbook


def load():
    refs = baseline()
    hist = defaultdict(list)
    for r in read("w22h-rounds.csv"):
        g.check(r, refs)
        rows = hist[
            (r["group"], r["strategy"], r["stack"], r["choice"]), r["field"], r["firm"]
        ]
        rows.append(r)
        assert len(rows) == int(r["period"])
        assert isclose(avg(rows, "pilot"), float(r["running"]), abs_tol=1e-8)
        assert isclose(
            float(r["score"])
            + float(r["financial_change"])
            + float(r["customer_change"]),
            float(r["pilot"]),
            abs_tol=1e-8,
        )
        offered = float(r["opportunities"])
        if offered:
            assert isclose(
                float(r["retention"]), float(r["retained"]) / offered, abs_tol=1e-8
            )
        else:
            assert not r["retention"]
    assert not refs and len(hist) == 606 and all(len(x) == 10 for x in hist.values())
    return hist


def avg(rows, k):
    return mean(float(x[k]) for x in rows)


def controls():
    yield from comparisons()
    for i, j in enumerate(PAIRS):
        yield (
            ST[i] + " league",
            ("league", STRATEGY[i], APPS[i], "prepared"),
            ("league", STRATEGY[i], APPS[j], "prepared"),
        )


def strategic_pairs(h):
    """Count improvements on both operating outcomes, without awarding index points."""
    segment_rows = {
        (r["stack"], r["choice"], r["firm"], r["period"]): r
        for r in read("w22f-rounds.csv")
    }
    labels = [
        ("Unit cost $", "Yield pp"),
        ("Premium $M", "Shipment margin $M"),
        ("Renewals pp", "Repeat contribution $M"),
        ("Share pp", "Contribution $M"),
    ]
    results = []
    for name, a, b in controls():
        i = STRATEGY.index(a[1])
        subset = h
        if a[0] == "league":
            subset = {k: v for k, v in h.items() if k[1] == str(i % 2)}

        def measures(rows):
            active = rows[4:]
            if i == 0:
                return avg(active, "cost"), 100 * avg(active, "production_yield")
            if i == 1:
                return 6 * avg(active, "premium_M"), 6 * avg(active, "launch_margin_M")
            if i == 2:
                return 100 * avg(active, "retention"), 6 * avg(active, "repeat_M")
            if a[0] == "F":
                target = a[3]
                actual = [
                    segment_rows[x["stack"], x["choice"], x["firm"], x["period"]]
                    for x in active
                ]
                return 100 * avg(actual, target + "_penetration"), 6 * avg(
                    actual, target + "_contribution_cents"
                ) / 1e8
            return 100 * avg(active, "penetration"), 6 * avg(active, "contribution_M")

        changes = []
        for _, aa, bb in pair(subset, a, b):
            x, y = measures(aa)
            u, v = measures(bb)
            changes.append((x - u, y - v))
        values = [mean(z) for z in zip(*changes)]
        results.append(
            [
                name,
                labels[i][0],
                values[0],
                labels[i][1],
                values[1],
                sum((x < 0 if i == 0 else x > 0) and y > 0 for x, y in changes),
                len(changes),
            ]
        )
    return results


def tables():
    h = load()

    def portfolio(strategy, app):
        return [
            r
            for (k, _, _), rows in h.items()
            if k == ("matrix", strategy, app, "prepared")
            for r in rows
        ]

    matrix = []
    for k in ["score", "pilot"]:
        scores = [[avg(portfolio(st, app), k) for app in APPS] for st in STRATEGY]
        intended = [scores[i][i] for i in range(4)]
        for i, row in enumerate(scores):
            matrix.append(
                [
                    k,
                    ST[i],
                    *row,
                    APPS[row.index(max(row))],
                    intended[i] - row[PAIRS[i]],
                    max(intended) - min(intended),
                ]
            )
    review = []
    firms = []
    key = []
    for name, a, b in controls():
        key.append([name, *a, *b])
        subset = h
        if a[0] == "league":
            field = str(STRATEGY.index(a[1]) % 2)
            subset = {k: v for k, v in h.items() if k[1] == field}
        pairs = pair(subset, a, b)
        changes = []
        for (field, firm), left, right in pairs:
            delta = [
                avg(left, k) - avg(right, k)
                for k in (
                    "score",
                    "pilot",
                    "financial_change",
                    "customer_change",
                    "profit",
                )
            ]
            delta[-1] *= 10
            changes.append(delta)
            firms.append([name, field, firm, *delta])
        before, after, fin, cust, profit = map(mean, zip(*changes))
        assert isclose(before + fin + cust, after, abs_tol=1e-8)
        review.append(
            [
                name,
                before,
                fin,
                cust,
                after,
                sum(x[1] > 1e-9 for x in changes),
                len(pairs),
                profit,
                min(x[1] for x in changes),
                max(x[1] for x in changes),
            ]
        )
    actions = []
    rates = []
    for choice in dict.fromkeys(k for k, _, _ in h):
        rows = [x for (k, _, _), rs in h.items() if k == choice for x in rs]
        active = [x for x in rows if int(x["period"]) >= 5]

        def pct(test):
            return 100 * mean(test(r) for r in active)

        rates.append(
            [
                *choice,
                *[
                    pct(lambda r: float(r["index_" + key]) >= 1)
                    for key in ("growth", "margin", "profit", "unit_cost")
                ],
                pct(lambda x: x["retention"] == ""),
                pct(lambda x: x["retention"] != "" and float(x["retention"]) >= 1),
                pct(lambda x: x["retention"] != "" and float(x["retention"]) <= 0.6),
            ]
        )
        actions.append(
            [
                *choice,
                avg(rows, "score"),
                avg(rows, "pilot"),
                10 * avg(rows, "profit"),
                avg(active, "cost"),
                avg(active, "production_yield") * 100,
                6 * avg(active, "launch_units"),
                6 * avg(active, "premium_M"),
                6 * avg(active, "launch_margin_M"),
                100 * mean(float(x["retention"]) for x in active if x["retention"]),
                6 * avg(active, "repeat_M"),
                active[0]["segment"],
                100 * avg(active, "penetration"),
                6 * avg(active, "contribution_M"),
            ]
        )
    return [
        (
            "Paired results",
            "A minus B. Add the two scoring changes to the official gap to get the pilot gap. Wins count positive pilot differences. The comparison key lists both portfolios.",
            [
                "Comparison",
                "Official gap",
                "Financial change",
                "Renewal change",
                "Pilot gap",
                "Wins",
                "Pairs",
                "Profit gap $M",
                "Worst",
                "Best",
            ],
            review,
        ),
        (
            "Strategic outcomes",
            "A minus B in R5–10. Lower cost is better. All other measures reward increases. Both counts firms improving on both measures. Focus uses the same segment for A and B.",
            [
                "Comparison",
                "First measure",
                "First change",
                "Second measure",
                "Second change",
                "Both",
                "Pairs",
            ],
            strategic_pairs(h),
        ),
        (
            "Strategy matrix",
            "Score is official. Pilot uses measured renewal volume and revised financial measures. Intended spread spans the four aligned portfolio averages.",
            [
                "Version",
                "Strategy",
                "MES",
                "Knowledge",
                "CRM",
                "SCM",
                "Highest",
                "Paired gap",
                "Intended spread",
            ],
            matrix,
        ),
        (
            "Business outcomes",
            "Index and profit cover ten rounds. Other measures cover R5–10. Money and launch units are totals per firm. Retention averages rolling rates. Premium ESS is the reference for undeclared firms.",
            [
                "Group",
                "Strategy",
                "Systems",
                "Decision",
                "Official",
                "Pilot",
                "Profit $M",
                "Unit cost",
                "Yield %",
                "Launch units",
                "Premium $M",
                "Shipment margin $M",
                "Retention %",
                "Repeat contribution $M",
                "Segment",
                "Share %",
                "Contribution $M",
            ],
            actions,
        ),
        (
            "Scale checks",
            "Percent of firm-rounds in rounds 5–10 at full financial credit, without renewal evidence or at a renewal boundary.",
            [
                "Group",
                "Strategy",
                "Systems",
                "Decision",
                "Revenue %",
                "Margin %",
                "Net income %",
                "Cost %",
                "No offers %",
                "Retention full %",
                "Retention zero %",
            ],
            rates,
        ),
        (
            "Firm detail",
            "Same company, same field, ten-round changes. Positive numbers favor A. Blank field indicates fixed rival decision schedules.",
            [
                "Comparison",
                "Field",
                "Firm",
                "Official gap",
                "Pilot gap",
                "Financial change",
                "Renewal change",
                "Profit gap $M",
            ],
            firms,
        ),
        (
            "Comparison key",
            "Controls removes Knowledge from the named portfolio. Matrix, E and F use fixed rival schedules. League and rivals rotate all six competitors.",
            [
                "Comparison",
                *[
                    side + " " + k
                    for side in ["A", "B"]
                    for k in ("group", "strategy", "stack", "choice")
                ],
            ],
            key,
        ),
    ]


if __name__ == "__main__":
    workbook(
        tables(),
        prefix="w22h",
        sheets=(
            "Strategic outcomes",
            "Paired results",
            "Business outcomes",
            "Strategy matrix",
        ),
    )
