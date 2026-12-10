"""P2 S4: the equal-weight firm score orders the archetype scripts."""

from __future__ import annotations

import math
from pathlib import Path

from app.transformation.model import load_content, run_scripts
from app.transformation.score import kpi_index, score_record

PACK = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation"


def _mean_firm(content, scripts):
    played = run_scripts(content, scripts)
    scores = {}
    for team in played.teams:
        scores.setdefault(team.name, [])
        for record in team.kpi_hist:
            scored = score_record(content, record)
            assert math.isclose(record["firm_score"], scored["firm"], rel_tol=1e-12, abs_tol=1e-12)
            assert set(record["perspectives"]) == set(content["scoring"]["perspectives"])
            scores[team.name].append(record["firm_score"])
    return {name: sum(values) / len(values) for name, values in scores.items()}


def test_equal_quarters_rank_the_archetypes():
    content = load_content(PACK)
    assert content["scoring"]["perspectives"] == {"financial": 0.25, "customer": 0.25, "internal": 0.25, "learning": 0.25}
    means = _mean_firm(content, ["competent"] * 2 + ["median"] * 2 + ["negligent"] * 2)
    order = [means["competent"], means["median"], means["negligent"]]
    assert order[0] > order[1] > order[2], order


def test_k4_is_reported_and_left_out_of_the_index():
    content = load_content(PACK)
    spec = content["scoring"]["kpis"]["K4_value"]
    assert spec["scale"] == "omit"
    assert kpi_index(spec, -3.0) is None
    record = {key: spec.get("start") or 0.0 for key, spec in content["scoring"]["kpis"].items()}
    record["K4_value"] = -12.0
    scored = score_record(content, record)
    assert "financial" in scored["perspectives"]


def test_new_kpis_follow_the_design_formulas():
    content = load_content(PACK)
    played = run_scripts(content, ["competent", "negligent"])
    competent, negligent = played.teams
    last = competent.kpi_hist[-1]
    assert 0.0 <= last["K19_trained"] <= 1.0
    assert 0.0 <= last["K22_on_time"] <= 1.0
    assert 0.0 <= last["K5_share"] <= 1.0
    # K19 counts each unit's people once, so full training of every unit is 1.
    assert last["K19_trained"] <= 1.0 + 1e-12
    # The negligent script slips the custom ERP; it should not beat the competent script on K22.
    assert competent.kpi_hist[-1]["K22_on_time"] >= negligent.kpi_hist[-1]["K22_on_time"]
    history = [row["operating_profit"] for row in competent.kpi_hist]
    opening = history[0]
    expected = sum(value - opening for value in history) - competent.spend
    assert math.isclose(last["K4_value"], expected, rel_tol=1e-12, abs_tol=1e-12)
    assert last["why"]["K19_trained"]["inputs"]
    assert last["why"]["K22_on_time"]["inputs"][0]["name"] == "needs"
    assert {item["name"] for item in last["why"]["K4_value"]["inputs"]} >= {"spend"}
    assert last["why"]["K5_share"]["inputs"]
