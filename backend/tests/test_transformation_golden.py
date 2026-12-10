"""P2 S1 golden test: the engine reproduces the reviewed design/10 model exactly.

The reference (design/10-battery-case/market_model.py) and the engine (app/transformation)
run the same archetype scripts in the same section mixes; every team's KPIs, money, data
errors, go-live rounds and round rows must match. The pack content is generated from the
reference's own constants, so a mismatch means the engine's formulas differ.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest

from app.transformation.model import DecisionError, load_content, run_scripts

ROOT = Path(__file__).resolve().parents[2]
QUELLIS = ROOT / "backend" / "packs" / "quellis_transformation"


@pytest.fixture(scope="module")
def reference():
    spec = importlib.util.spec_from_file_location("market_model_ref", ROOT / "design" / "10-battery-case" / "market_model.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def content():
    return load_content(QUELLIS)


def _close(a, b, where):
    if isinstance(a, float) or isinstance(b, float):
        assert math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12), (where, a, b)
    else:
        assert a == b, (where, a, b)


MIXES = {
    "N=6 mixed": ["competent"] * 2 + ["median"] * 2 + ["negligent"] * 2,
    "N=10 mixed": ["competent"] * 3 + ["median"] * 4 + ["negligent"] * 3,
    "N=10 all competent": ["competent"] * 10,
    "N=10 all median": ["median"] * 10,
}


@pytest.mark.parametrize("mix", list(MIXES))
@pytest.mark.parametrize("perfect", [False, True])
def test_engine_matches_reference(reference, content, mix, perfect):
    names = MIXES[mix]
    ref_teams = reference.run(names, perfect_forecast=perfect)
    ours = run_scripts(content, names, perfect_forecast=perfect).teams
    for i, (r, o) in enumerate(zip(ref_teams, ours)):
        who = f"{mix} team {i} ({names[i]})"
        for key in ("rev", "gm", "op", "spend", "budget_left", "inv", "fill", "churn_prev", "last_demand", "last_order"):
            _close(r[key], getattr(o, key), f"{who} {key}")
        assert r["golive"] == o.golive, who
        assert r["platform"] == o.platform, who
        for e in r["err"]:
            _close(r["err"][e], o.err[e], f"{who} err {e}")
        assert set(r["spend_lines"]) == set(o.spend_lines), who
        for line in r["spend_lines"]:
            _close(r["spend_lines"][line], o.spend_lines[line], f"{who} spend {line}")
        assert r["rows"] == o.rows, who
        assert len(r["kpi_hist"]) == len(o.kpi_hist) == content["rounds"]
        for t, (rk, ok) in enumerate(zip(r["kpi_hist"], o.kpi_hist), 1):
            for key, value in rk.items():
                _close(value, ok[key], f"{who} R{t} {key}")


def test_both_refuse_an_over_budget_script(reference, content):
    reference.SCRIPTS["_overspend"] = [(1, dict(buy=k, rollout="none", train=0, licences=1, cutover="bigbang"))
                                       for k in ("sap", "hybrid_erp", "custom_erp")]
    try:
        with pytest.raises(reference.ScriptError):
            reference.run(["_overspend", "median"])
    finally:
        del reference.SCRIPTS["_overspend"]
    content = {**content, "scripts": {**content["scripts"], "_overspend": [
        {"round": 1, "buy": k, "rollout": "none", "train": 0, "licences": 1, "cutover": "bigbang"} for k in ("sap", "hybrid_erp", "custom_erp")]}}
    with pytest.raises(DecisionError, match="over budget"):
        run_scripts(content, ["_overspend", "median"])


def test_engine_meets_the_design_targets(content):
    """design/10's calibration targets, checked on the engine itself."""
    teams = {t.name: t for t in run_scripts(content, MIXES["N=6 mixed"]).teams}
    c, md, g = (teams[a].rev for a in ("competent", "median", "negligent"))
    assert 175 <= c <= 225 and 130 <= md <= 170 and 85 <= g <= 125, (c, md, g)
    late = lambda team, key: sum(h[key] for h in team.kpi_hist[5:]) / 5  # noqa: E731
    for key, higher in (("K11_yield", True), ("K8_on_time", True), ("K15_ap_match", True), ("NPS", True),
                        ("DQ_index", True), ("K18_uptime", True), ("K16_close_days", False), ("K6_churn", False),
                        ("op_margin", True)):
        v = [late(teams[a], key) for a in ("competent", "median", "negligent")]
        assert (v[0] > v[1] > v[2]) if higher else (v[0] < v[1] < v[2]), (key, v)
    assert teams["negligent"].rows[-1][7] < teams["negligent"].rows[0][7] * 0.85  # negligent revenue declines


def test_the_comparison_detects_a_changed_constant(reference, content):
    """Guards the golden test itself: one nudged constant must show up as a difference."""
    nudged = {**content, "kpis": {**content["kpis"], "rules": {**content["kpis"]["rules"],
              "K11_yield": {**content["kpis"]["rules"]["K11_yield"], "best": 0.961}}}}
    ref = reference.run(MIXES["N=6 mixed"])
    ours = run_scripts(nudged, MIXES["N=6 mixed"]).teams
    assert not math.isclose(ref[0]["rev"], ours[0].rev, rel_tol=1e-12)
