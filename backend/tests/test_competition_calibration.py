"""WIRE-04: 0.9.0 calibration, dominance, viability and constraint diagnostics gates."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import competition_explain as explain
from app.transformation import competition_scoring as scoring
from app.transformation.competition import DecisionError, new_section, run_round
from app.transformation.competition_calibrate import (
    ALIGNED,
    MISALIGNED,
    SCENARIOS,
    check_competition_calibration,
    run_scripted_section,
)

ROOT = Path(__file__).resolve().parents[1]
PACK_090 = ROOT / "packs" / "quellis_transformation_090"
PACK_080 = ROOT / "packs" / "quellis_transformation_080"
_CONTENT = None


def content():
    global _CONTENT
    if _CONTENT is None:
        _CONTENT = load_runtime_pack(PACK_090).transformation
    return copy.deepcopy(_CONTENT)


def _roster_keys(roster):
    keys = []
    for entry in roster:
        if isinstance(entry, str):
            keys.append(entry)
        elif isinstance(entry, dict):
            keys.append(str(entry.get("key") or entry.get("script")))
        else:
            keys.append(str(entry[0]))
    return keys


@pytest.fixture(scope="module")
def report():
    return check_competition_calibration(content())


def test_calibration_gate_passes(report):
    failed = [check for check in report["checks"] if not check["passed"]]
    assert failed == [], failed
    assert report["passed"] is True
    assert len(report["checks"]) >= 20
    labels = {check["label"] for check in report["checks"]}
    assert "Baseline normalized index is identical for identical starting profiles" in labels
    assert "Every scenario roster uses distinct team keys (including the 6-team gate)" in labels
    assert "No single strategy dominates: each aligned strategy wins a scenario or leads a segment" in labels
    assert "Focus Strategy is in the scenario matrix with reported score, margin and debt" in labels
    assert "6-team gate reports emergency debt and survival for every competent firm" in labels
    # Dominance is covered for all four aligned strategies by scenario wins or a segment edge.
    dominance = report["dominance"]
    winning_scripts = set(dominance["winners"].values())
    assert winning_scripts <= set(ALIGNED)
    assert len(winning_scripts) >= 2
    for script in ALIGNED:
        assert script in winning_scripts or dominance["segment_edges"].get(script), script
    # Every competent firm-run reports explicit emergency debt and survival data.
    viability = report["viability"]
    assert len(viability) >= 16
    for row in viability:
        assert {"scenario", "key", "script", "last4_op_margin", "emergency_debt_max", "survival_rounds"} <= set(row)
        assert row["baseline_op_margin"] > 0
        assert row["last4_op_margin"] > 0
        assert row["emergency_debt_max"] <= 1e-6
        assert row["survival_rounds"] == [] and row["survival_warning_any"] is False
    # The 6-team gate reports all four competent firms (including both cost leaders).
    mixed = [row for row in viability if row["scenario"] == "mixed_6"]
    assert {row["key"] for row in mixed} == {"cost_a", "cost_b", "diff", "intimacy"}
    assert all(row["emergency_debt_max"] <= 1e-6 and row["survival_rounds"] == [] for row in mixed)
    # Focus report contains scores, margin and debt alongside the other strategies.
    assert report["focus"]["scenario"] in SCENARIOS
    assert report["focus"]["last4_op_margin"] > 0
    assert report["focus"]["emergency_debt_max"] <= 1e-6
    # 0.8.0 stays unregistered in this calibration path.
    assert "competition" not in load_runtime_pack(PACK_080).transformation


def test_rosters_are_distinct_and_duplicate_team_keys_refuse():
    for label, roster in SCENARIOS.items():
        keys = _roster_keys(roster)
        assert len(keys) == len(set(keys)), (label, keys)
    mixed_keys = _roster_keys(SCENARIOS["mixed_6"])
    assert len(mixed_keys) == 6 and len(set(mixed_keys)) == 6
    assert {"cost_a", "cost_b"} <= set(mixed_keys)
    focus_rosters = [roster for roster in SCENARIOS.values()
                     if any(entry[-1] == "competent_focus_strategy" for entry in roster)]
    assert len(focus_rosters) >= 2
    block = content()["competition"]
    with pytest.raises(DecisionError):
        new_section(block, [
            {"key": "dup", "name": "One", "strategy": "cost_leadership", "objectives": []},
            {"key": "dup", "name": "Two", "strategy": "differentiation", "objectives": []},
        ])
    with pytest.raises(DecisionError):
        new_section(block, [
            {"key": block["incumbents"][0]["key"], "name": "Collides", "strategy": "cost_leadership",
             "objectives": []},
        ])


def test_scripted_scenarios_deterministic_and_conserved():
    first = run_scripted_section(content(), SCENARIOS["benchmark_4"], rounds=6)
    second = run_scripted_section(content(), SCENARIOS["benchmark_4"], rounds=6)
    assert json.dumps([t.records for t in first.teams], sort_keys=True) == \
        json.dumps([t.records for t in second.teams], sort_keys=True)
    six = run_scripted_section(content(), SCENARIOS["mixed_6"], rounds=3)
    assert len(six.teams) == 6
    assert len({team.key for team in six.teams}) == 6
    for section in (first, six):
        for team in section.teams:
            for record in team.records:
                assert record["balance_sheet"]["balanced"]
                assert record["cash_flow"]["reconciles"]
                assert abs(record["trial_balance_sum"]) < 1e-6
                assert record["budget_left"] >= -1e-7
                assert record["bridges"]["score"]["check"] < 1e-6
                assert record["bridges"]["share"]["total"]["check"] < 1e-6
                assert record["bridges"]["demand"]["check"] < 1e-6
                assert record["bridges"]["pl"]["check"] < 1e-6
                for unit in record["units"].values():
                    assert abs(unit["adoption"] + unit["workaround_share"] - 1.0) < 1e-9
        for seg in section.pack["segments"]:
            sk = seg["key"]
            assert abs(sum(section.prev_shares[actor][sk] for actor in section.prev_shares) - 1.0) < 1e-9
        # Supplier capacity is closed in the latest round.
        latest = {t.key: t.records[-1] for t in section.teams}
        for skey in next(iter(latest.values()))["suppliers"]:
            cap = latest[next(iter(latest))]["suppliers"][skey]["capacity"]
            total_alloc = sum(record["suppliers"][skey]["allocation"] for record in latest.values())
            assert total_alloc <= cap + 1e-6
            if latest[next(iter(latest))]["suppliers"][skey]["total_want"] >= cap - 1e-9:
                assert abs(total_alloc - cap) < 1e-5
    # Genuine baseline: each opening index is the common scorecard applied to its baseline
    # KPIs (no baseline-only shift); identical profiles/strategies are checked by the gate.
    for section in (first, six):
        for team in section.teams:
            raw = scoring.score_record(section.pack, team.baseline_kpis,
                                       {"share": team.start_share, "revenue": team.start_revenue})
            assert team.baseline_score["firm_score"] == pytest.approx(raw["firm_score"], abs=1e-9)


def test_ordering_viability_and_no_dominance(report):
    scores = report["scores"]
    benchmark = scores["benchmark_4"]
    for key in ("cost", "diff", "intimacy"):
        assert benchmark[key] > benchmark["misaligned"] + 0.05, (key, benchmark)
    # Cost Leadership aligned beats the misaligned cost leader, median and negligent.
    weak = scores["cost_vs_weak"]
    assert weak["cost"] > weak["misaligned"] > weak["median"] > weak["negligent"]
    assert weak["negligent"] < 0.45
    # Focus Strategy is scored with its margin and debt reported next to the others.
    focus = scores["focus_vs_cost"]
    assert focus["focus"] > focus["median"] + 0.10
    assert report["focus"]["last4_op_margin"] > 0
    assert report["focus"]["emergency_debt_max"] <= 1e-6
    assert scores["focus_vs_aligned"]["focus"] > scores["focus_vs_aligned"]["median"] + 0.10
    assert report["dominance"]["segment_edges"].get("competent_focus_strategy")
    # 6-team distinct-key gate: every competent firm beats median/negligent with positive margin and no debt.
    mixed = scores["mixed_6"]
    for key in ("cost_a", "cost_b", "diff", "intimacy"):
        assert mixed[key] > mixed["median"] > mixed["negligent"], (key, mixed)
    # No single script wins every scenario; weak scripts never win.
    winners = report["winners"]
    assert len(set(winners.values())) >= 2
    assert set(winners.values()) <= set(ALIGNED)
    # Check aligned operating margins and KPI discrimination in a scripted run.
    section = run_scripted_section(content(), SCENARIOS["benchmark_4"])
    for team in section.teams:
        if team.key == "misaligned":
            continue
        last4 = [record["kpis"]["op_margin"] for record in team.records[-4:]]
        assert sum(last4) / len(last4) > 0, (team.key, last4)
        assert not any(record.get("survival_warning") for record in team.records), team.key
        indices = list(team.records[-1]["kpi_indices"].values())
        interior = sum(1 for idx in indices if 1e-6 < idx < 1 - 1e-6) / len(indices)
        assert interior >= 0.5, (team.key, interior)


def test_diagnostic_coverage_across_scripted_and_dedicated_scenarios(report):
    block = content()["competition"]
    section = run_scripted_section(content(), SCENARIOS["benchmark_4"])
    seen: set[str] = set()
    for team in section.teams:
        for record in team.records:
            notes = explain.diagnostics(block, record)
            assert isinstance(notes, list)
            for note in notes:
                for prefix in ("Lag:", "Strategy coherence", "Low strategy fit", "Unused capability",
                               "Stockout", "Supplier constraint", "Supplier market tight",
                               "Outgunned", "Floor/ceiling"):
                    if prefix in note:
                        seen.add(prefix)
    assert {"Lag:", "Strategy coherence", "Stockout", "Supplier constraint", "Supplier market tight",
            "Outgunned", "Floor/ceiling"} <= seen

    # Dedicated overload scenario.
    overload = content()["competition"]
    overload["unit_groups"]["operations"]["change_capacity"] = 5
    teams = [{"key": "alpha", "name": "Alpha", "strategy": "cost_leadership",
              "objectives": ["operational_excellence"]}]
    sec = new_section(overload, copy.deepcopy(teams))
    recs = []
    for t in range(1, 4):
        decisions = {"alpha": [{"op": "buy", "option": "cloud", "rollout": "role", "train": 1.0, "cutover": "phased"},
                               {"op": "buy", "option": "siemens_mes", "rollout": "role", "train": 1.0, "cutover": "phased"}]
                     if t == 1 else []}
        recs.append(run_round(sec, decisions)["alpha"])
    assert any("Change overload" in note for note in explain.diagnostics(overload, recs[-1]))

    # Dedicated support shortfall + stalled adoption scenario.
    thin = content()["competition"]
    thin["constants"]["support"]["base_hours"] = 1
    sec = new_section(thin, copy.deepcopy(teams))
    recs = []
    for t in range(1, 4):
        decisions = {"alpha": [{"op": "buy", "option": "kingdee", "rollout": "role", "train": 1.0, "cutover": "phased"},
                               {"op": "buy", "option": "siemens_mes", "rollout": "role", "train": 1.0, "cutover": "phased"}]
                     if t == 1 else []}
        recs.append(run_round(sec, decisions)["alpha"])
    notes = explain.diagnostics(thin, recs[-1])
    assert any("Support constraint" in note for note in notes)
    assert any("Adoption stalled" in note for note in notes)

    # Dedicated excess-inventory scenario (high safety-stock target relative to the flex band).
    stock = content()["competition"]
    stock["constants"]["plant"]["safety_stock"] = 1.0
    sec = new_section(stock, copy.deepcopy(teams))
    record = run_round(sec, {})["alpha"]
    assert record["ops"]["end_inventory"] > 0.10 * record["ops"]["sold"]
    assert any("Excess inventory" in note for note in explain.diagnostics(stock, record))


def test_no_cosmetic_pack_coverage():
    content_ = content()
    block = content_["competition"]
    assert len(content_["options"]) == len(block["options"]) == 42
    assert len(block["unit_groups"]) == len(block["unit_cap_prefs"]) == 9
    assert len(block["addons"]) == len(content_["decision_fields"]["addons"]) == 5
    assert set(block["strategies"]) == set(content_["display"]["strategy_notes"])
    assert set(block["objectives"]) == {row["key"] for row in content_["objectives"]["selectable"]}
    # Every option has authored causal attributes.
    for key, option in block["options"].items():
        assert option["family_mix"] and abs(sum(option["family_mix"].values()) - 1.0) < 1e-5, key
        assert option["unit_scope"] and abs(sum(option["unit_scope"].values()) - 1.0) < 1e-5, key
        assert option["change_load"] > 0 and option["caps"], key
    # All capability keys are consumable by at least one internal unit.
    all_caps = {cap for option in content_["options"].values() for cap in option["caps"]}
    all_caps |= {cap for addon in content_["decision_fields"]["addons"].values() for cap in addon["caps"]}
    pref_caps = {cap for prefs in block["unit_cap_prefs"].values() for cap in prefs}
    assert all_caps <= pref_caps
    # Every authored programme and hire role has a non-cosmetic effect.
    for key, row in block["programs"].items():
        assert (any(float(row.get(field, 0) or 0) > 0 for field in
                    ("capture_bonus", "adoption_bonus", "alignment_bonus", "lead_reduction",
                     "change_capacity_bonus", "trust_bonus", "turnover_bonus"))
                or bool(row.get("kpi_effects")) or row.get("governance_drift_multiplier") is not None), key
    for key, row in block["hires"].items():
        assert (float(row.get("support_hours", 0) or 0) > 0
                or float(row.get("change_capacity_bonus", 0) or 0) > 0
                or bool(row.get("capability_bonus"))), key
    # 0.8 remains frozen and outside this calibration path.
    assert "competition" not in load_runtime_pack(PACK_080).transformation
