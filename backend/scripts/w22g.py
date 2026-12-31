"""W22G. Reconcile scoring first. Rescore immutable evidence without market feedback."""

import csv
import gzip
import json
from collections import defaultdict
from math import isclose
from statistics import mean, correlation

from scripts.w22g_capture import expected, check, opening, ROOT
from scripts.w22_review import STRATEGY, APPS, PAIRS
from scripts.w22_results import ST

PROFILES = {
    "cost_leadership": {"cost_kwh", "yield", "inventory_turns"},
    "differentiation": {"op_margin", "revenue_growth", "share"},
    "customer_supplier_intimacy": {"churn", "nps", "on_time"},
    "focus_strategy": {"share", "op_margin", "fill"},
}
SERVICE = ("fill", "on_time", "nps", "churn")
MODELS = (
    "Current",
    "Wider scales",
    "Churn to share",
    "Finance 35",
    "Profit proxy",
    "Strategy 1.5",
    "Strategy 2",
    "Combined",
)


def weights(pack, emphasis=(), factor=1, finance=False):
    w = {}
    for p, budget in pack["perspectives"].items():
        if finance:
            budget = {
                "financial": 0.35,
                "customer": 0.20,
                "internal": 0.25,
                "learning": 0.20,
            }[p]
        group = {
            k: x["weight"] * (factor if k in emphasis else 1)
            for k, x in pack["kpis"].items()
            if x["perspective"] == p
        }
        for k, v in group.items():
            w[k] = 100 * budget * v / sum(group.values())
    assert isclose(sum(w.values()), 100)
    return w


def extreme(delta, base, spec):
    """Optimistic per-pair bound. Preserve each perspective and 50–150% KPI limits."""
    result = 0
    for p in {r["perspective"] for r in spec.values()}:
        keys = [k for k, v in spec.items() if v["perspective"] == p]
        left = sum(base[k] for k in keys) / 2
        for k in sorted(keys, key=delta.get, reverse=True):
            add = min(left, base[k])
            result += delta[k] * (base[k] / 2 + add)
            left -= add
    return result


def clip(v):
    return min(1, max(0, v))


def scale(x, lo, hi):
    return (x - lo) / (hi - lo)


def dot(a, b):
    return sum(v * b[k] for k, v in a.items())


def scenarios(raw, idx, net, st, ws):
    wide = dict(
        idx,
        op_margin=clip(raw["op_margin"] / 0.25),
        revenue_growth=clip(scale(raw["revenue_growth"], 0.7, 2)),
    )
    # Replace modeled churn's 3.75 points with market share, retaining NPS.
    single = dict(idx, churn=idx["share"])
    # Net income divided by handover sales. Replace half the growth weight.
    proxy = dict(idx, revenue_growth=(idx["revenue_growth"] + clip(net / 0.15)) / 2)
    base, finance, soft, strong = ws[st]
    return dict(
        zip(
            MODELS,
            [
                dot(base, idx),
                dot(base, wide),
                dot(base, single),
                dot(finance, idx),
                dot(base, proxy),
                dot(soft, idx),
                dot(strong, idx),
                dot(soft, dict(proxy, churn=idx["share"])),
            ],
            strict=True,
        )
    )


def load():
    pack, _, h = json.loads(opening(*([True] * 12)))
    revenue = {x[-1]["firm_name"]: x[-1]["kpis"]["revenue_growth"] for x in h.values()}
    spec = pack["kpis"]
    base = weights(pack)
    ws = {
        s: (
            base,
            weights(pack, finance=True),
            weights(pack, keys, 1.5),
            weights(pack, keys, 2),
        )
        for s, keys in PROFILES.items()
    }
    baseline = expected()
    hist = defaultdict(list)
    with gzip.open(ROOT / "w22g-evidence.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            check(r, baseline)
            raw = {k: float(r[k]) for k in spec}
            unbound = {k: scale(raw[k], v["low"], v["high"]) for k, v in spec.items()}
            idx = {k: clip(v) for k, v in unbound.items()}
            assert all(
                isclose(v, float(r["idx_" + k]), abs_tol=1e-9) for k, v in idx.items()
            )
            assert isclose(
                raw["revenue_growth"] * revenue[r["firm"]],
                float(r["revenue"]),
                abs_tol=1e-8,
            )
            st = r["strategy"]
            net = float(r["profit"])
            models = scenarios(raw, idx, net / revenue[r["firm"]], st, ws)
            assert isclose(models["Current"], float(r["score"]), abs_tol=1e-8)
            key = r["group"], st, r["stack"], r["choice"]
            rows = hist[key, r["field"], r["firm"]]
            rows.append((raw, unbound, idx, models, net))
            assert int(r["period"]) == len(rows)
            assert isclose(
                mean(x[3]["Current"] for x in rows),
                float(r["cumulative"]),
                abs_tol=1e-8,
            )
    assert not baseline and all(len(rows) == 10 for rows in hist.values())
    return spec, base, hist


def comparisons():
    for i, j in enumerate(PAIRS):

        def matrix(app, case="prepared"):
            return "matrix", STRATEGY[i], APPS[app], case

        yield ST[i] + " paired", matrix(i), matrix(j)
        for c, label in [
            ("low_training", "training"),
            ("no_redesign_rights", "redesign"),
            ("single_objective", "BI objective"),
        ]:
            yield ST[i] + " " + label, matrix(i), matrix(i, c)

    def e(stack, choice="full", group="E"):
        return group, STRATEGY[1], stack, choice

    def f(stack, choice="premium_ess"):
        return "F", STRATEGY[3], stack, choice

    combo = "Knowledge+SCM+MES"
    crm = ("matrix", STRATEGY[1], "salesforce", "prepared")
    yield "Launch vs CRM", e(combo, "staged"), crm
    yield "Launch vs full Knowledge", e(combo, "staged"), e("Knowledge")
    yield "Knowledge added", e(combo, "staged"), e(combo, "control", "controls")
    yield "Capacity vs full", e("Knowledge", "capacity"), e("Knowledge")
    yield "MES launch vs CRM", e("Knowledge+MES"), crm
    yield "Focus duo vs CRM", f("SCM+CRM"), f("CRM")
    yield "Focus duo vs SCM", f("SCM+CRM"), f("SCM")
    yield "Focus duo vs MES", f("SCM+CRM"), f("MES")
    for app in ["SCM", "SCM+CRM"]:
        for seg in ("premium_ess", "innovation_ev", "volume_oem", "service_industrial"):
            yield app + " " + seg, f(app, seg), f(app, "undeclared")
    yield (
        "Rivals launch vs CRM",
        e(combo, "staged", "rivals"),
        e("CRM", "full", "rivals"),
    )
    for seg in ("premium_ess", "innovation_ev", "volume_oem", "service_industrial"):
        yield (
            "Rivals Focus " + seg,
            ("rivals", STRATEGY[3], "SCM+CRM", seg),
            ("rivals", STRATEGY[3], "CRM", seg),
        )


def pair(hist, left, right):
    a = {(field, firm): rows for (k, field, firm), rows in hist.items() if k == left}
    b = {(field, firm): rows for (k, field, firm), rows in hist.items() if k == right}
    assert a.keys() == b.keys() and len(a) in (6, 24)
    return [(key, a[key], b[key]) for key in sorted(a)]


def audit(spec, base, hist):
    summary = []
    details = []
    models = []
    fields = []
    overlap = []
    bounds = []
    for name, left, right in comparisons():
        pairs = pair(hist, left, right)
        a = [r for _, aa, _ in pairs for r in aa]
        b = [r for _, _, bb in pairs for r in bb]

        def avg(rows, i, k):
            return mean(r[i][k] for r in rows)

        def diff(i, k):
            return avg(a, i, k) - avg(b, i, k)

        delta = {k: diff(2, k) for k in spec}
        gap = diff(3, "Current")
        assert isclose(dot(base, delta), gap, abs_tol=1e-8)
        by = {
            p: sum(delta[k] * base[k] for k in spec if spec[k]["perspective"] == p)
            for p in ("financial", "customer", "internal", "learning")
        }
        profit = (sum(x[4] for x in a) - sum(x[4] for x in b)) / len(pairs)
        summary.append(
            [
                name,
                len(pairs),
                avg(a, 3, "Current"),
                avg(b, 3, "Current"),
                gap,
                profit,
                *by.values(),
                sum(delta[k] * base[k] for k in SERVICE),
                extreme(delta, base, spec),
                sum(
                    sum(base[k] for k in spec if spec[k]["perspective"] == p)
                    * max(delta[k] for k in spec if spec[k]["perspective"] == p)
                    for p in by
                ),
            ]
        )
        for k, s in spec.items():
            details.append(
                [
                    name,
                    s["perspective"],
                    k,
                    base[k],
                    avg(a, 0, k),
                    avg(b, 0, k),
                    avg(a, 2, k),
                    avg(b, 2, k),
                    base[k] * delta[k],
                    base[k] * diff(1, k),
                ]
            )
        for side, rows in (("A", a), ("B", b)):
            active = [r for i, r in enumerate(rows) if i % 10 >= 4]
            for k in spec:
                bounds.append(
                    [
                        name,
                        side,
                        k,
                        100 * mean(r[2][k] == 0 for r in active),
                        100 * mean(r[2][k] == 1 for r in active),
                        base[k] * mean(max(0, r[1][k] - 1) for r in rows),
                        base[k] * mean(max(0, -r[1][k]) for r in rows),
                    ]
                )
        for model in MODELS:
            changes = []
            for (field, firm), aa, bb in pairs:
                v = avg(aa, 3, model) - avg(bb, 3, model)
                changes.append(v)
                fields.append([name, field, firm, model, v])
            models.append(
                [
                    name,
                    model,
                    mean(changes),
                    sum(v > 1e-9 for v in changes),
                    len(changes),
                    min(changes),
                    max(changes),
                ]
            )
        # Paired differences remove the firm and common quarter from correlations.
        u = {
            k: [
                x[0][k] - y[0][k]
                for i, (x, y) in enumerate(zip(a, b, strict=True))
                if i % 10 >= 4
            ]
            for k in SERVICE
        }

        def corr(x, y):
            return correlation(x, y) if len(set(x)) > 1 and len(set(y)) > 1 else None

        overlap.append(
            [
                name,
                *[delta[k] * base[k] for k in SERVICE],
                corr(u["nps"], u["churn"]),
                corr(u["fill"], u["on_time"]),
                corr(u["on_time"], u["nps"]),
            ]
        )
    return summary, details, models, fields, overlap, bounds


def fairness(hist):
    """Same business records scored under every alternative strategic profile."""
    pack, _, _ = json.loads(opening(*([True] * 12)))
    matrix = [
        (key, rows)
        for key, rows in hist.items()
        if key[0][0] == "matrix" and key[0][-1] == "prepared"
    ]
    out = []
    for factor in (1.5, 2):
        profiles = [weights(pack, PROFILES[st], factor) for st in STRATEGY]
        for ((_, st, app, _), _, firm), rows in matrix:
            scores = [mean(dot(w, r[2]) for r in rows) for w in profiles]
            out.append(
                [
                    factor,
                    st,
                    app,
                    firm,
                    mean(r[3]["Current"] for r in rows),
                    *scores,
                    max(scores) - min(scores),
                ]
            )
    return out


def niche():
    """Replace generic share by target penetration or target contribution for BOTH firms."""
    from scripts.w22_results import read

    p, _, history = json.loads(opening(*([True] * 12)))
    prior = {x[-1]["firm_name"]: x[-1] for x in history.values()}
    out = []
    generic = p["kpis"]["share"]
    w = weights(p)["share"]

    def index(x):
        return clip(scale(x, generic["low"], generic["high"]))

    rows = read("w22f-rounds.csv")
    with gzip.open(ROOT / "w22g-evidence.csv.gz", "rt") as f:
        lookup = {
            (r["stack"], r["choice"], r["firm"], int(r["period"])): float(
                r["idx_share"]
            )
            for r in csv.DictReader(f)
            if r["group"] == "F"
        }
    for segment in [s["key"] for s in p["segments"]]:
        for a, ca, b, cb in [
            ("SCM", segment, "SCM", "undeclared"),
            ("SCM+CRM", segment, "SCM+CRM", "undeclared"),
            ("SCM+CRM", segment, "CRM", segment),
            ("SCM+CRM", segment, "MES", segment),
        ]:
            results = []
            for firm, start in prior.items():
                share = start["shares"][segment]
                sales = (
                    start["demand_by_segment"][segment]
                    * start["segment_offers"][segment]["price"]
                )
                assert share > 0 and sales > 0

                def values(stack, c):
                    subset = [
                        r
                        for r in rows
                        if r["firm"] == firm
                        and r["stack"] == stack
                        and r["choice"] == c
                    ]
                    assert len(subset) == 10
                    res = []
                    for r in subset:
                        current = float(r["score"])
                        actual = lookup[stack, c, firm, int(r["period"])]
                        penetration = index(float(r[segment + "_penetration"]) / share)
                        contribution = clip(
                            float(r[segment + "_contribution_cents"])
                            / 1e8
                            / sales
                            / 0.30
                        )
                        res.append(
                            (
                                current,
                                current + w * (penetration - actual),
                                current + w * (contribution - actual),
                            )
                        )
                    return [mean(z) for z in zip(*res)]

                results.append(
                    [x - y for x, y in zip(values(a, ca), values(b, cb), strict=True)]
                )
            out.append([segment, a, b + " " + cb, *[mean(z) for z in zip(*results)]])
    return out


def objectives(hist):
    """Separate the effect of changing the scorecard from changing operations."""
    pack, _, _ = json.loads(opening(*([True] * 12)))
    out = []
    for i, st in enumerate(STRATEGY):
        primary = PROFILES[st] if i != 3 else PROFILES[STRATEGY[2]]
        first = weights(pack, primary, 1.5)
        both = weights(
            pack, primary | {"forecast_accuracy", "dq_index", "close_days"}, 1.5
        )
        a = ("matrix", st, APPS[i], "prepared")
        b = (*a[:3], "single_objective")
        for (_, firm), aa, bb in pair(hist, a, b):
            real = mean(
                x[3]["Current"] - y[3]["Current"] for x, y in zip(aa, bb, strict=True)
            )
            same = mean(
                dot(both, x[2]) - dot(both, y[2]) for x, y in zip(aa, bb, strict=True)
            )
            change = mean(dot(both, y[2]) - dot(first, y[2]) for y in bb)
            out.append([ST[i], firm, real, same, change, same + change])
    return out


def tables():
    spec, base, hist = load()
    summary, details, models, fields, overlap, bounds = audit(spec, base, hist)
    key = [[n, *a, *b] for n, a, b in comparisons()]
    weights_table = [
        [k, v["perspective"], v["low"], v["high"], base[k], v["name"]]
        for k, v in spec.items()
    ]
    matrix = []
    for model in MODELS:
        scores = []
        for i, st in enumerate(STRATEGY):
            means = [
                mean(
                    r[3][model]
                    for (k, _, _), rows in hist.items()
                    if k == ("matrix", st, app, "prepared")
                    for r in rows
                )
                for app in APPS
            ]
            scores.append(means[i])
            matrix.append(
                [
                    model,
                    ST[i],
                    *means,
                    means[i] - means[PAIRS[i]],
                    APPS[means.index(max(means))],
                ]
            )
        for row in matrix[-4:]:
            row.append(max(scores) - min(scores))
    return [
        (
            "Attribution",
            "Point changes are A minus B across ten rounds. Service is part of Customer. The two upper bounds optimize each comparison separately while keeping all four perspective budgets fixed.",
            [
                "Comparison",
                "Pairs",
                "A index",
                "B index",
                "Gap",
                "Profit gap $M",
                "Financial",
                "Customer",
                "Internal",
                "Learning",
                "Service subset",
                "50–150% bound",
                "Unrestricted bound",
            ],
            summary,
        ),
        (
            "Sensitivity",
            "Each alternative reuses identical operating records. Wins count positive paired index gaps. The first sheet and comparison key identify A and B.",
            ["Comparison", "Model", "Gap", "Wins", "Pairs", "Min", "Max"],
            models,
        ),
        (
            "Strategy matrix",
            "All four prepared portfolios include ERP and BI. Intended spread is the difference between the highest and lowest intended scores across all four strategies.",
            [
                "Model",
                "Strategy",
                "MES",
                "Knowledge",
                "CRM",
                "SCM",
                "Paired gap",
                "Highest",
                "Intended spread",
            ],
            matrix,
        ),
        (
            "KPI detail",
            "Relative measures use the firm's round zero denominator. Raw and normalized columns are ten-round means. Straight line extends the scale beyond both boundaries for diagnosis only.",
            [
                "Comparison",
                "Perspective",
                "KPI",
                "Max points",
                "Raw A",
                "Raw B",
                "Index A",
                "Index B",
                "Points gap",
                "Straight line",
            ],
            details,
        ),
        (
            "Floors and ceilings",
            "Boundary frequencies cover R5–10. Excess and shortfall measure mean ten-round points outside the scale before clipping. A measure exactly at the cap has zero excess.",
            [
                "Comparison",
                "Side",
                "KPI",
                "Floor %",
                "Ceiling %",
                "Excess",
                "Shortfall",
            ],
            bounds,
        ),
        (
            "Service overlap",
            "First four measures show cumulative point gaps. Correlations use paired raw differences within company and quarter in rounds 5–10. Blank indicates zero variance.",
            [
                "Comparison",
                "Fill",
                "On time",
                "NPS",
                "Churn",
                "NPS vs churn",
                "Fill vs on time",
                "On time vs NPS",
            ],
            overlap,
        ),
        (
            "Focus measures",
            "Replace all 6.25 share points with a common target measure for both portfolios. Figures are cumulative point gaps, including the undeclared comparator.",
            [
                "Segment",
                "Portfolio A",
                "Portfolio B",
                "Current",
                "Penetration",
                "Contribution",
            ],
            niche(),
        ),
        (
            "Objective risk",
            "Adding Improved Decision Making to the primary objective. The same-rubric gap uses both objectives for both firms. The rubric effect changes only the weights on the single-objective record.",
            [
                "Strategy",
                "Firm",
                "Current gap",
                "Same rubric",
                "Rubric effect",
                "Variable rubric gap",
            ],
            objectives(hist),
        ),
        (
            "Strategy risk",
            "Score the same ten operating records under all four profiles. Spread measures the advantage attainable from weight selection alone, independent of any change in business outcomes.",
            [
                "Multiplier",
                "Actual strategy",
                "App",
                "Firm",
                "Current",
                "Cost",
                "Differentiation",
                "Intimacy",
                "Focus",
                "Spread",
            ],
            fairness(hist),
        ),
        (
            "Firm gaps",
            "All deltas compare the same firm and field. Rotating competition changes opponents' positions. Empty field denotes fixed decision schedules for the other five firms.",
            ["Comparison", "Field", "Firm", "Model", "Gap"],
            fields,
        ),
        (
            "Weights",
            "A measure at the zero threshold or worse gets no points. The full threshold or better earns all points. A falling scale rewards lower values.",
            [
                "KPI",
                "Perspective",
                "Zero threshold",
                "Full threshold",
                "Max points",
                "Measure",
            ],
            weights_table,
        ),
        (
            "Comparison key",
            "Group controls removes Knowledge from the named portfolio. Matrix uses W22A–D. E and F use W22E–F focal decisions. Rivals uses rotations.",
            [
                "Comparison",
                *[
                    side + " " + k
                    for side in ["A", "B"]
                    for k in ["group", "strategy", "stack", "choice"]
                ],
            ],
            key,
        ),
    ]


def publish(
    data=None,
    *,
    prefix="w22g",
    sheets=("Attribution", "Sensitivity", "KPI detail", "Strategy matrix"),
):
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    if data is None:
        data = tables()
    for title, note, headers, rows in data:
        ws = wb.create_sheet(title)
        ws.sheet_view.showGridLines = False
        ws.freeze_panes = "B5"
        for i, text in enumerate([title, note], 1):
            ws.merge_cells(
                start_row=i, start_column=1, end_row=i, end_column=len(headers)
            )
            c = ws.cell(i, 1, text)
            c.font = Font(color="FFFFFF", bold=i == 1, size=15 if i == 1 else 11)
            c.fill = PatternFill("solid", fgColor="14344B" if i == 1 else "016A70")
            c.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
            ws.row_dimensions[i].height = 34 if i == 1 else 48
        ws.append([])
        ws.append(headers)
        for row in rows:
            assert len(row) == len(headers)
            ws.append(row)
        for j, key in enumerate(headers, 1):
            ws.column_dimensions[get_column_letter(j)].width = max(
                16,
                len(key) + 4,
                *[len(r[j - 1]) + 3 for r in rows if isinstance(r[j - 1], str)],
            )
        style = [
            PatternFill("solid", fgColor=x) for x in ("DBEDED", "F0F6F9", "FFFFFF")
        ]
        fonts = [Font(color="12374A", bold=x) for x in [False, True]]
        for row in ws.iter_rows(min_row=4):
            for cell in row:
                cell.fill = style[0 if cell.row == 4 else 1 + cell.row % 2]
                cell.font = fonts[int(cell.row == 4 or cell.column == 1)]
                if isinstance(cell.value, float):
                    cell.number_format = "0.000;[Red](0.000);0.000"
        ws.auto_filter.ref = f"A4:{get_column_letter(len(headers))}{ws.max_row}"
        if title in sheets:
            with (
                ROOT / (prefix + "-" + title.lower().replace(" ", "-") + ".csv")
            ).open("w") as f:
                w = csv.writer(f, lineterminator="\n")
                w.writerow(headers)
                w.writerows(rows)
    dest = ROOT / f"MIS-Sim-{prefix.upper()}.xlsx"
    wb.save(dest)
    saved = load_workbook(dest, read_only=True)
    for title, _, headers, rows in data:
        assert saved[title].max_row == len(rows) + 4 and saved[title].max_column == len(
            headers
        )
    saved.close()


if __name__ == "__main__":
    publish()
