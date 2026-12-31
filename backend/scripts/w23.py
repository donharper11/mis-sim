"""W23: bounded scorecard review on matched W22 decisions. Run from backend."""

import csv
import gzip
import json
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

from app.scorecard_weights import GROUPS, valid, company_card
from app.services.grading import _firm_grade
from app.transformation import competition_scoring as scoring
from scripts.w22_league import commands, competition, opening, NAMES
from scripts.w22g import APPS, STRATEGY, PAIRS, ST, pair, comparisons
from scripts.w22_results import ROOT, read
from scripts.w22g_capture import expected, check

MODES = ("Equal", "Aligned", "Swapped", "Opportunistic")
PRESETS = [(40, 15, 30, 15), (25, 25, 20, 30), (20, 40, 20, 20), (25, 35, 25, 15)]


def weights(i, mode, first=None):
    values = (25,) * 4
    if mode == "Aligned":
        values = PRESETS[i]
    elif mode == "Swapped":
        values = PRESETS[PAIRS[i]]
    elif mode == "Opportunistic" and first:
        strongest = sorted(GROUPS, key=first.get, reverse=True)[:2]
        values = tuple(40 if k in strongest else 10 for k in GROUPS)
    w = dict(zip(GROUPS, values, strict=True))
    assert valid(w)
    return w


def points(p, w):
    return sum(p[k] * w[k] for k in GROUPS)


def run_market(job):
    field, shift = job
    roles = [(i, i) for i in range(4)] + [(i, PAIRS[i]) for i in (field, field + 2)]
    seats = {str((n + shift) % 6 + 1): role for n, role in enumerate(roles)}
    seed = opening(*([True] * 12))
    histories = {}
    records = []
    for mode in MODES:
        s = competition.section_from_state(*json.loads(seed))
        hist = histories[mode] = {k: [] for k in seats}
        for t in range(1, 11):
            plans = {}
            for k, (i, j) in seats.items():
                plan = plans[k] = commands(i, j, "prepared", t)
                if t == 1 and mode in ("Aligned", "Swapped"):
                    plan.append(dict(bsc=weights(i, mode)))
                if t == 2 and mode == "Opportunistic":
                    plan.append(dict(bsc=weights(i, mode, hist[k][0]["perspectives"])))
            rows = competition.run_round(s, plans)
            for k, (i, j) in seats.items():
                r = rows[k]
                hist[k].append(r)
                ref = histories["Equal"][k][-1 if mode == "Equal" else t - 1]
                for key in ("kpis", "income_statement", "perspectives", "share"):
                    assert r[key] == ref[key], (job, k, t, key)
                w = weights(i, mode, hist[k][0]["perspectives"] if t > 1 else None)
                card = company_card(r, s.pack["perspectives"])
                assert abs(points(r["perspectives"], w) - 100 * card["score"]) < 1e-8
                for key in ("firm_score", "cumulative_score", "rank", "round_rank"):
                    assert r[key] == ref[key], (job, mode, k, t, key)
                assert (
                    abs(
                        100 * r["firm_score"]
                        - points(r["perspectives"], weights(i, "Equal"))
                    )
                    < 1e-8
                )
                assert (
                    abs(mean(x["firm_score"] for x in hist[k]) - r["cumulative_score"])
                    < 1e-9
                )
                assert r["bridges"]["score"]["check"] < 1e-8
                if mode == "Equal":
                    records.append(
                        dict(
                            field=field,
                            shift=shift,
                            firm=NAMES[int(k) - 1],
                            period=t,
                            app=APPS[j],
                            strategy=STRATEGY[i],
                            score=r["firm_score"] * 100,
                            profit_M=r["income_statement"]["net_income"],
                            cumulative=r["cumulative_score"] * 100,
                        )
                    )

    def grade(rows, mode):
        return _firm_grade([{"transformation": {"record": r}} for r in rows], mode)

    # Verify official grades and solo ranks before recreating the old W23
    # counterfactual table from ungraded company scores.
    for h in histories.values():
        for k, rows in h.items():
            for basis in ("average", "final"):
                assert grade(rows, basis) == grade(histories["Equal"][k], basis)
            assert (
                scoring.standings({**histories["Equal"], k: rows})[k]["rank"]
                == histories["Equal"][k][-1]["rank"]
            )
    for h in histories.values():
        for k, rows in h.items():
            h[k] = [
                dict(r, firm_score=company_card(r, s.pack["perspectives"])["score"])
                for r in rows
            ]
        for k, standing in scoring.standings(h).items():
            h[k][-1].update(standing)
    report = []
    for k, (i, j) in seats.items():
        for mode, h in histories.items():
            r = h[k][-1]
            base = histories["Equal"][k][-1]
            assert r["rank"] == scoring.standings(h)[k]["rank"]
            alone = scoring.standings({**histories["Equal"], k: h[k]})[k]["rank"]
            report.append(
                dict(
                    field=field,
                    shift=shift,
                    firm=NAMES[int(k) - 1],
                    strategy=ST[i],
                    app=APPS[j],
                    mode=mode,
                    **weights(i, mode, h[k][0]["perspectives"]),
                    index=100 * r["cumulative_score"],
                    gain=100 * (r["cumulative_score"] - base["cumulative_score"]),
                    original_rank=base["rank"],
                    rank=r["rank"],
                    solo_rank=alone,
                    profit_M=sum(x["income_statement"]["net_income"] for x in h[k]),
                )
            )
    return records, report


def save(name, rows):
    with (ROOT / ("w23-" + name + ".csv")).open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def league(verify_only=False):
    def key(r):
        return tuple(
            str(r[k]) for k in ("field", "shift", "firm", "period", "strategy", "app")
        )

    refs = {key(r): r for r in read("w22ad-league.csv")}
    assert len(refs) == 720
    report = []
    opening(*([True] * 12))
    with ProcessPoolExecutor(4) as pool:
        for records, rows in pool.map(run_market, product(range(2), range(6))):
            for r in records:
                ref = refs.pop(key(r))
                for col in ("score", "profit_M", "cumulative"):
                    assert abs(float(ref[col]) - r[col]) < 1e-8
            report.extend(rows)
    assert not refs
    if verify_only:
        prior = read("w23-league.csv")
        assert len(prior) == len(report) == 288
        for old, new in zip(prior, report, strict=True):
            assert old["firm"] == new["firm"] and old["mode"] == new["mode"]
            assert abs(float(old["index"]) - new["index"]) < 1e-8
        print(
            "PASS: 12 markets, 288 histories, 2880 firm-rounds. Official scores, ranks and grades invariant. Company scores match W23."
        )
    else:
        save("league", report)


def frozen():
    pack, _, _ = json.loads(opening(*([True] * 12)))
    refs = expected()
    hist = defaultdict(list)
    with gzip.open(ROOT / "w22g-evidence.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            check(r, refs)
            idx = {k: float(r["idx_" + k]) for k in pack["kpis"]}
            score = scoring.score_from_indices(pack, idx)
            p = score["perspectives"]
            assert abs(float(r["score"]) - 100 * score["firm_score"]) < 1e-8
            rows = hist[
                (r["group"], r["strategy"], r["stack"], r["choice"]),
                r["field"],
                r["firm"],
            ]
            i = STRATEGY.index(r["strategy"])
            assert int(r["period"]) == len(rows) + 1
            first = rows[0] if rows else None
            rows.append(
                dict(
                    **p,
                    profit=float(r["profit"]),
                    **{m: points(p, weights(i, m, first)) for m in MODES},
                )
            )
            assert abs(mean(x["Equal"] for x in rows) - float(r["cumulative"])) < 1e-8
    assert not refs and len(hist) == 534 and all(len(x) == 10 for x in hist.values())
    out = []
    for name, a, b in comparisons():
        pairs = pair(hist, a, b)

        def avg(rows, k):
            return mean(x[k] for x in rows)

        delta = {k: mean(avg(x, k) - avg(y, k) for _, x, y in pairs) for k in GROUPS}
        # Exact maximum for a common, fixed 10–40 rubric on both sides.
        # Put the remaining 60 points on the two biggest mean differences.
        ceiling = points(delta, weights(0, "Opportunistic", delta))
        for m in MODES:
            gaps = [avg(x, m) - avg(y, m) for _, x, y in pairs]
            if m != "Opportunistic":
                assert mean(gaps) <= ceiling + 1e-8
            out.append(
                dict(
                    comparison=name,
                    mode=m,
                    pairs=len(pairs),
                    left=mean(avg(x, m) for _, x, y in pairs),
                    right=mean(avg(y, m) for _, x, y in pairs),
                    gap=mean(gaps),
                    wins=sum(g > 1e-8 for g in gaps),
                    profit_gap_M=mean(
                        10 * (avg(x, "profit") - avg(y, "profit")) for _, x, y in pairs
                    ),
                    fixed_ceiling=ceiling,
                    **{k: 100 * v for k, v in delta.items()},
                )
            )
    save("comparisons", out)
    matrix = []
    for m, i in product(MODES, range(4)):
        scores = {}
        for app in APPS:
            rows = [
                x
                for (case, _, _), v in hist.items()
                if case == ("matrix", STRATEGY[i], app, "prepared")
                for x in v
            ]
            assert len(rows) == 60
            scores[app] = avg(rows, m)
        matrix.append(
            dict(
                mode=m,
                strategy=ST[i],
                **scores,
                highest=max(scores, key=scores.get),
                intended=scores[APPS[i]],
            )
        )
    save("matrix", matrix)


def report():
    from scripts.w22g import publish

    def convert(v):
        try:
            return float(v) if "." in v or "e-" in v else int(v)
        except ValueError:
            return v

    def data(name):
        return [
            {k: convert(v) for k, v in row.items()}
            for row in read("w23-" + name + ".csv")
        ]

    trials = data("league")
    pairs = data("comparisons")
    matrix = data("matrix")
    assert len(trials) == 288
    summary = []
    gaming = []
    for m in MODES:
        rows = [r for r in trials if r["mode"] == m]
        assert len(rows) == 72
        aligned = {
            (r["field"], r["shift"], r["firm"]): r
            for r in trials
            if r["mode"] == "Aligned"
        }
        beaten = 0
        for r in rows:
            other = [
                a
                for (field, shift, firm), a in aligned.items()
                if (field, shift) == (r["field"], r["shift"]) and firm != r["firm"]
            ]
            own = aligned[r["field"], r["shift"], r["firm"]]
            assert len(other) == 5 and all(
                abs(a["index"] - r["index"]) > 1e-9 for a in other
            )
            r["vs_aligned_rank"] = 1 + sum(a["index"] > r["index"] for a in other)
            beaten += r["vs_aligned_rank"] < own["rank"]
        gaming.append(
            [
                m,
                mean(r["gain"] for r in rows),
                sum(r["gain"] > 1e-8 for r in rows),
                sum(r["solo_rank"] < r["original_rank"] for r in rows),
                sum(r["solo_rank"] == 1 and r["original_rank"] > 1 for r in rows),
                sum(r["rank"] != r["original_rank"] for r in rows),
                sum(r["rank"] == 1 and r["original_rank"] > 1 for r in rows),
                beaten,
            ]
        )
        for i, st in enumerate(ST):

            def seats(app):
                return {
                    r["firm"]: r["index"]
                    for r in rows
                    if r["strategy"] == st and r["field"] == i % 2 and r["app"] == app
                }

            left, right = seats(APPS[i]), seats(APPS[PAIRS[i]])
            assert len(left) == 6 and left.keys() == right.keys()
            gaps = [left[k] - right[k] for k in left]
            p = next(
                r for r in pairs if r["mode"] == m and r["comparison"] == st + " paired"
            )
            best = next(
                r["highest"] for r in matrix if r["strategy"] == st and r["mode"] == m
            )
            summary.append(
                [
                    st,
                    m,
                    APPS[i],
                    APPS[PAIRS[i]],
                    p["gap"],
                    p["wins"],
                    mean(gaps),
                    sum(g > 1e-8 for g in gaps),
                    best,
                    p["profit_gap_M"],
                    p["fixed_ceiling"],
                ]
            )
    tabs = [
        (
            "Strategic fit",
            "Ten-round mean index differences out of 100. Wins are out of six starts. Ceiling maximizes the focal gap under one common fixed allocation.",
            "Strategy|Mode|Intended|Alternative|Focal gap|Wins|League gap|League wins|Best focal app|Profit gap $M|Fixed ceiling".split(
                "|"
            ),
            summary,
        ),
        (
            "Ranking",
            "72 positions in 12 markets. Solo changes one team against equal-weight peers. All changes every team. Final column compares a single switch against aligned peers.",
            "Mode|Mean gain|Gain count|Solo climbed|Solo new first|All changed ranks|All new winners|Climbed vs aligned".split(
                "|"
            ),
            gaming,
        ),
    ]
    for title, note, rows in [
        (
            "Matrix",
            "Six matched starting companies per cell. Intended is the score for the proposed strategy fit.",
            matrix,
        ),
        (
            "Comparisons",
            "Last four columns are differences in perspective scores before weighting. Profit is the ten-round net income difference in millions.",
            pairs,
        ),
        (
            "League",
            "Each row represents one ten-round run for a firm. Weights shown apply from round 2. Opportunistic teams start at 25% each.",
            trials,
        ),
    ]:
        tabs.append((title, note, list(rows[0]), [list(x.values()) for x in rows]))
    publish(tabs, prefix="w23", sheets=("Strategic fit", "Ranking"))


if __name__ == "__main__":
    frozen()
    league()
    report()
