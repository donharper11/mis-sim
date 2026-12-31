"""Offline audit invariants. No dependence on a particular portfolio winning."""

from itertools import product
import pytest
from scripts.w22g import extreme, clip, scale, load, audit, fairness, niche, objectives


def test_extreme_matches_enumerated_vertices():
    # Unequal weights, independent perspective limits, negative as well as positive differences.
    base = dict(a=10, b=15, c=5, d=20)
    spec = {k: {"perspective": "first" if k in "ab" else "second"} for k in base}
    for vals in product((-0.8, 0.1, 0.7), repeat=4):
        d = dict(zip(base, vals))
        possible = [
            a * d["a"] + (25 - a) * d["b"] + c * d["c"] + (25 - c) * d["d"]
            for a, c in product((5, 15), (2.5, 7.5))
        ]
        assert extreme(d, base, spec) == pytest.approx(max(possible))


def test_lower_cost_has_greater_credit():
    assert [clip(scale(v, 90, 58)) for v in (100, 90, 74, 58, 50)] == [0, 0, 0.5, 1, 1]


def test_all_trials_reconcile(monkeypatch):
    from pathlib import Path

    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    spec, base, hist = load()
    assert len(hist) == 534 and len(spec) == 21
    assert sum(base.values()) == pytest.approx(100)
    summary, details, models, fields, overlap, bounds = audit(spec, base, hist)
    for (
        name,
        n,
        a,
        b,
        gap,
        profit,
        fin,
        cust,
        internal,
        learning,
        svc,
        upper,
        free,
    ) in summary:
        assert a - b == pytest.approx(gap)
        assert fin + cust + internal + learning == pytest.approx(gap)
        assert gap <= upper + 1e-9 and upper <= free + 1e-9
        for row in (r for r in details if r[0] == name):
            data = {r[1]: r for r in bounds if r[0] == name and r[2] == row[2]}
            assert row[-1] - (data["A"][5] - data["B"][5]) + (
                data["A"][6] - data["B"][6]
            ) == pytest.approx(row[-2])
        baseline = next(r for r in models if r[0] == name and r[1] == "Current")
        assert baseline[2] == pytest.approx(gap) and baseline[4] == n
    assert len(fairness(hist)) == 192
    assert len(objectives(hist)) == 24
    assert len(niche()) == 16
