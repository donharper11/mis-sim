"""P2 S4: every computed KPI's why names the inputs the formula used."""

from __future__ import annotations

import math
from pathlib import Path

from app.transformation.model import apply_decisions, effective_use, kpis, load_content, new_team, run_scripts, update_data_quality
from app.transformation.why import explain_step4

PACK = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation"


def test_why_matches_the_kpi_and_names_its_inputs():
    content = load_content(PACK)
    played = run_scripts(content, ["competent", "median", "negligent"])
    for team in played.teams:
        for record in team.kpi_hist:
            why = record["why"]
            for name, rule in content["kpis"]["rules"].items():
                assert math.isclose(why[name]["value"], record[name], rel_tol=1e-12, abs_tol=1e-12)
                named = {item["name"] for item in why[name]["inputs"]}
                for ref in rule["weights"]:
                    expect = "fit_avg" if ref == "@fit_avg" else ref[1:] if ref.startswith("@") else ref
                    assert expect in named
                for item in why[name]["inputs"]:
                    if item["name"] in ("fit_avg",) or item["name"] in content["kpis"]["rules"]:
                        continue
                    assert "data_quality" in item
            assert math.isclose(why["NPS"]["value"], record["NPS"], rel_tol=0, abs_tol=0)
            assert why["NPS"]["inputs"][0]["name"] == content["kpis"]["nps"]["from"]
            assert {item["name"] for item in why["DQ_index"]["inputs"]} == set(content["data"]["entities"])
            for name in content["kpis"]["drift"]:
                assert why[name]["drift"]["stopped_by"] == content["kpis"]["drift"][name]["stopped_by"]
            assert {"sold", "price"} <= {item["name"] for item in why["revenue"]["inputs"]}
            assert {"materials", "conversion", "sold"} <= {item["name"] for item in why["K3_cost_kwh"]["inputs"]}
            assert {"sold", "demand"} <= {item["name"] for item in why["K9_fill"]["inputs"]}


def test_drift_is_named_when_nothing_stops_it():
    content = load_content(PACK)
    team = new_team(content, "idle")
    why = None
    for t in range(1, 3):
        apply_decisions(content, team, t, [])
        update_data_quality(content, team, t)
        E, fit = effective_use(content, team, t)
        got = kpis(content, team, t, E, fit)
        why = explain_step4(content, team, t, E, fit)
        for name, value in got.items():
            assert why[name]["value"] == value or math.isclose(why[name]["value"], value, rel_tol=1e-12, abs_tol=1e-12)
    assert why["K11_yield"]["drift"]["applied"] is True
    assert why["K11_yield"]["drift"]["stopped_by"] == "production_execution"
