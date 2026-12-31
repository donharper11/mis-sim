import json
from copy import deepcopy
from statistics import mean

import pytest
from app.transformation import (
    competition,
    operations,
    score_evidence,
    shadow_score as shadow,
)
from scripts.w22_review import commands, opening, STACKS


def test_pinning():
    with pytest.raises(competition.DecisionError, match="commercial execution"):
        operations.configure({}, None, shadow=True)
    pack, state, h = json.loads(opening(*([True] * 13)))
    old, prior, inherited = json.loads(opening(*([True] * 12)))
    assert h == inherited
    for p, s in [(old, state), (pack, prior)]:
        with pytest.raises(competition.DecisionError, match="Outcome scorecard"):
            competition.section_from_state(p, s, h)


def test_renewal_window():
    def entry(n, kept):
        return {
            "operating_value": {
                "agreements": {
                    "x": [dict(quantity_milli=n, status="Renewed" if kept else "Lost")]
                }
            }
        }

    assert shadow.renewals([])["rate"] is None
    assert shadow.renewals([entry(500, True)])["rate"] is None
    assert (
        shadow.renewals(
            [
                entry(9000, True),
                entry(1000, False),
                entry(3000, True),
                entry(2000, False),
                entry(2000, True),
            ]
        )["rate"]
        == 5 / 8
    )


def test_pilot_comparison_and_replay(monkeypatch):
    monkeypatch.setitem(STACKS, "review", ())
    old, s = [
        competition.section_from_state(*json.loads(opening(*([True] * k))))
        for k in (12, 13)
    ]
    seen = unpriced = False
    for t in range(1, 11):
        plans = {str(i + 1): commands(i, i, "prepared", t) for i in range(4)}
        plans["1"] = commands(1, 1, "prepared", t)
        if t == 6:
            state, history = json.loads(
                json.dumps(
                    [
                        competition.section_to_state(s),
                        {f.key: f.records for f in s.teams},
                    ]
                )
            )
            restored = competition.section_from_state(s.pack, state, history)
        rows = competition.run_round(s, plans)
        ordinary = competition.run_round(old, plans)
        if t == 6:
            assert rows == competition.run_round(restored, plans)
        for f in s.teams:
            r = rows[f.key]
            assert {k: v for k, v in r.items() if k != "shadow_score"} == ordinary[
                f.key
            ]
            p = r["shadow_score"]
            assert p["cumulative"] == pytest.approx(
                mean(x["shadow_score"]["score"] for x in f.records if x["round"] > 0)
            )
            assert p["score"] == pytest.approx(mean(p["perspectives"].values()))
            for name in ("internal", "learning"):
                assert p["perspectives"][name] == r["perspectives"][name]
            recent = [x for x in f.records if x["round"] > 0][-4:]
            seg = [v for x in recent for v in x["commercial"].values()]
            customer = p["outcomes"]["customers"]
            assert customer["kept"] == sum(x["retained_milli"] for x in seg)
            assert customer["offered"] == sum(x["offered_milli"] for x in seg)
            if p["outcomes"]["innovation"]["premium_cents"]:
                assert t >= 6 and f.key == "1"
                seen = True
            elif f.key == "2" and p["outcomes"]["innovation"]["kept"]:
                unpriced = True
            if t == 10:
                changed = [
                    *f.records[:-1],
                    dict(r, strategy="arbitrary", objectives=[], focus_segment=None),
                ]
                assert shadow.close(changed) == p
    assert seen and unpriced
    history["1"][-1]["shadow_score"]["score"] += 0.01
    with pytest.raises(competition.DecisionError, match="Saved outcome scorecard"):
        competition.section_from_state(s.pack, state, history)
    f = s.teams[3]
    rec = deepcopy(f.records[-1])
    rec["income_statement"]["net_income"] = 0
    rec["operating_value"]["agreements"] = {}
    history = [*f.records[:-1], rec]
    for i in range(-4, -1):
        history[i] = dict(history[i], operating_value={"agreements": {}})
    p = shadow.close(history)
    assert p["financial"]["profit"] == pytest.approx(0.2)
    assert p["outcomes"]["customers"]["rate"] is None and p["retention_index"] == 0.5
    f.records[-1]["shadow_score"]["score"] += 0.01
    with pytest.raises(ValueError, match="Outcome scorecard"):
        score_evidence.audit(s, f, list(enumerate(f.records, -3)))


def test_replay_independent_normalization(monkeypatch):
    import csv
    import gzip
    from pathlib import Path
    from scripts.w22h_results import load, strategic_pairs
    from scripts.w22_results import ROOT

    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    h = load()
    assert len(strategic_pairs(h)) == 41

    def clipped(x):
        return min(1, max(0, x))

    checked = 0
    with gzip.open(ROOT / "w22g-evidence.csv.gz", "rt") as stream:
        for x in csv.DictReader(stream):
            k = tuple(x[n] for n in ("group", "strategy", "stack", "choice"))
            r = h[k, x["field"], x["firm"]][int(x["period"]) - 1]

            def raw(n):
                return float(x[n])

            def idx(n):
                return raw("idx_" + n)

            anchor = raw("revenue") / raw("revenue_growth")
            financial = 6.25 * (
                clipped((raw("revenue_growth") - 0.7) / 1.3)
                + clipped(raw("op_margin") / 0.25)
                + clipped((raw("profit") / anchor + 0.05) / 0.25)
                + idx("cost_kwh")
            )
            old = 8.75 * (idx("revenue_growth") + idx("op_margin")) + 7.5 * idx(
                "cost_kwh"
            )
            retention = (
                clipped((float(r["retention"]) - 0.60) / 0.40)
                if r["retention"]
                else 0.5
            )
            assert float(r["pilot"]) == pytest.approx(
                raw("score") + financial - old + 3.75 * (retention - idx("churn")),
                abs=1e-8,
            )
            checked += 1
    assert checked == 5340
