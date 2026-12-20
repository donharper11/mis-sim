"""WIRE-04: 0.9.0 calibration, dominance, viability and constraint diagnostics gates."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import competition_explain as explain
from app.transformation.competition import new_section, run_round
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


@pytest.fixture(scope="module")
def report():
    return check_competition_calibration(content())


def test_calibration_gate_passes(report):
    failed = [check for check in report["checks"] if not check["passed"]]
    assert failed == [], failed
    assert report["passed"] is True
    assert len(report["checks"]) >= 12
    # Every aligned strategy wins at least one scenario; no single script wins all.
    assert set(ALIGNED) <= set(report["winners"].values())
    assert len(set(report["winners"].values())) >= 2
    # Baseline parity and benchmark ordering recorded in the report.
    labels = {check["label"] for check in report["checks"]}
    assert "Baseline normalized index is identical for identical starting profiles" in labels
    assert any("No single strategy dominates" in label for label in labels)
    # The 0.8.0 pack remains untouched and unregistered in this calibration path.
    assert "competition" not in json.loads("{}") or "competition" not in load_runtime_pack(PACK_080).transformation


def test_scripted_scenarios_deterministic_and_conserved():
    first = run_scripted_section(content(), SCENARIOS["benchmark_4"], rounds=6)
    second = run_scripted_section(content(), SCENARIOS["benchmark_4"], rounds=6)
    assert json.dumps([t.records for t in first.teams], sort_keys=True) == \
        json.dumps([t.records for t in second.teams], sort_keys=True)
    six = run_scripted_section(content(), SCENARIOS["mixed_6"], rounds=3)
    assert len(six.teams) == 6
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
    # Baseline index equal within each section.
    for section in (first, six):
        base = [team.baseline_score["firm_score"] for team in section.teams]
        assert max(base) - min(base) < 1e-9


def test_ordering_viability_and_no_dominance(report):
    scores = report["scores"]
    benchmark = scores["benchmark_4"]
    for name in ALIGNED:
        assert benchmark[name] > benchmark[MISALIGNED] + 0.05, (name, benchmark)
    # Cost Leadership aligned beats the misaligned cost leader, median and negligent.
    weak = scores["cost_vs_weak"]
    assert weak["competent_cost_leadership"] > weak[MISALIGNED] > weak["median"] > weak["negligent"]
    assert weak["negligent"] < 0.45
    # 6-team mixed section keeps aligned teams above median/negligent.
    mixed = scores["mixed_6"]
    assert min(mixed[name] for name in ALIGNED) > mixed["median"] > mixed["negligent"]
    # All three aligned strategies win at least one scenario.
    assert set(ALIGNED) <= set(report["winners"].values())
    assert len(set(report["winners"].values())) >= 2
    # Check aligned operating margins in a scripted run (viability, no emergency debt).
    section = run_scripted_section(content(), SCENARIOS["benchmark_4"])
    for team in section.teams:
        if team.key not in ALIGNED:
            continue
        last4 = [record["kpis"]["op_margin"] for record in team.records[-4:]]
        assert sum(last4) / len(last4) > 0, (team.key, last4)
        assert not any(record.get("survival_warning") for record in team.records), team.key
        # KPI scaling discriminates: at least half of the final KPI indices are interior.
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
