"""Pack 0.8.0 C16-6: Chapter 5 IT Powerhouse programs and deterministic modifiers."""

from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).parent))
from test_quellis_pack import _engine as _base_engine  # noqa: E402

from app.simulation.content import load_runtime_pack  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import CommandV1, SheetPatchV1  # noqa: E402
from app.transformation import programs  # noqa: E402
from app.transformation.model import (  # noqa: E402
    DecisionError,
    _check_programs,
    apply_decisions,
    check_content,
    effective_use,
    load_content,
    new_section,
    new_team,
    run_round,
    run_scripts,
)
from app.transformation.models import TransformationRoundV1  # noqa: E402
from app.transformation.present import build_student_view  # noqa: E402
from app.transformation.runtime import _known, model_decisions, team_from_json, team_to_json  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PACK_070 = ROOT / "backend" / "packs" / "quellis_transformation"
PACK_080 = ROOT / "backend" / "packs" / "quellis_transformation_080"


def _content():
    return load_content(PACK_080)


def _labels(content):
    return {unit: unit.replace("_", " ").title() for unit in content["units"]}


def _view(content, team, commands=None, history=None, round_number=1):
    return build_student_view(
        content, round_number=round_number, revision=0, locked=False,
        commands=commands or [], team=team, history=history or [], unit_labels=_labels(content),
    )


def _program(key, target=None):
    command = {"key": f"program_{key}"[:48], "op": "model_program", "program": key}
    if target:
        command["target"] = target
    return command


def _make_live(team, key, *, go_live=1, adopt=0.5, licences=1.0):
    team.golive[key] = go_live
    team.buy[key] = {
        "buy": key, "rollout": "basic", "train": 1.0, "licences": licences, "cutover": "bigbang",
        "addons": {}, "rollout_sponsor": 0,
    }
    team.adopt[key] = adopt


def _entry(program_key, target=None, round_number=0, multiplier=1.0):
    return {
        "program": program_key, "target": target, "round": round_number,
        "cost": programs.cost_of(_content(), program_key), "effect_multiplier": multiplier,
    }


def _active_team(content, program_key, target=None, *, objective=None):
    team = new_team(content, "with")
    if objective:
        team.objectives = [objective]
    team.programs = [_entry(program_key, target, round_number=0)]
    return team


def test_pack_080_program_catalogue_schema_and_070_untouched():
    old, new = load_content(PACK_070), _content()
    assert "programs" not in old
    block = new["programs"]
    assert block["max_per_round"] == 2
    assert block["repeat_multiplier"] == 0.6 and block["repeat_floor"] == 0.25
    assert set(block["categories"]) == {"organizational", "managerial", "social"}
    rows = block["items"]
    assert len(rows) == 8
    expected = {
        "process_redesign_sprint": ("PB-01", "Process redesign sprint", "organizational", "golive", 1, 0.12),
        "decision_rights_workshop": ("PB-02", "Decision-rights workshop", "organizational", "unit", 1, 0.03),
        "executive_roadshow": ("PB-03", "Executive roadshow", "managerial", "none", 2, 0.06),
        "power_user_bootcamp": ("PB-04", "Power-user bootcamp", "managerial", "unit", 2, 0.08),
        "innovation_challenge": ("PB-05", "Innovation challenge", "managerial", "none", 1, 0.04),
        "technical_college_partnership": ("PB-06", "Technical college partnership", "social", "none", 2, 0.10),
        "vendor_implementation_partner": ("PB-07", "Vendor implementation partner", "social", "golive", 1, 0.15),
        "industry_standards_group": ("PB-08", "Industry standards group", "social", "none", 2, 0.05),
    }
    assert {key: (row["code"], row["name"], row["complement"], row["target_kind"], row["duration_rounds"], row["cost"])
            for key, row in rows.items()} == expected
    for key, row in rows.items():
        assert row["what"] and row["involves"] and row["effect_label"] and row["calendar_title"]
        assert row["effects"]
    assert rows["process_redesign_sprint"]["effects"] == {"capture_bonus": 0.25}
    assert rows["executive_roadshow"]["effects"] == {"adoption_bonus": 0.08}
    assert rows["innovation_challenge"]["effects"] == {"alignment_bonus": 0.08, "alignment_objective": "innovation", "alignment_min_fit": 0.5}
    assert rows["technical_college_partnership"]["effects"]["hire_lead_reduction"] == 1
    assert rows["vendor_implementation_partner"]["effects"]["risk_slip_mitigation"] is True
    assert rows["industry_standards_group"]["effects"]["governance_drift_multiplier"] == 0.5
    check_content(new)
    broken = copy.deepcopy(new)
    broken["programs"]["items"].pop("industry_standards_group")
    with pytest.raises(ValueError, match="at least eight programs"):
        _check_programs(broken)
    broken = copy.deepcopy(new)
    broken["programs"]["items"]["process_redesign_sprint"]["complement"] = "magic"
    with pytest.raises(ValueError, match="unknown complement"):
        _check_programs(broken)
    broken = copy.deepcopy(new)
    broken["programs"]["repeat_floor"] = 0.9
    with pytest.raises(ValueError, match="repeat_floor"):
        _check_programs(broken)
    broken = copy.deepcopy(new)
    broken["programs"]["items"]["process_redesign_sprint"]["effects"]["kpi_effects"] = {"K99_fake": 0.1}
    with pytest.raises(ValueError, match="invalid KPI effect"):
        _check_programs(broken)
    broken = copy.deepcopy(new)
    broken["programs"]["items"]["process_redesign_sprint"]["effects"]["unknown_effect"] = 1
    with pytest.raises(ValueError, match="unsupported effect"):
        _check_programs(broken)


def test_neutral_080_parity_with_070_when_no_programs_and_070_rejects_programs():
    old, new = load_content(PACK_070), _content()
    a, b = run_scripts(old, ["competent", "median", "negligent"]).teams, run_scripts(new, ["competent", "median", "negligent"]).teams
    for left, right in zip(a, b):
        for key in ("rev", "gm", "op", "spend", "budget_left", "inv", "fill", "churn_prev", "last_demand", "last_order"):
            assert math.isclose(getattr(left, key), getattr(right, key), rel_tol=1e-11, abs_tol=1e-11), (left.name, key)
        assert left.rows == right.rows
        assert left.spend_lines == right.spend_lines
        assert all("programs" not in row for row in right.kpi_hist)
        assert all("programs" not in row for row in left.kpi_hist)
        assert left.programs == [] and right.programs == []
    assert round(b[0].kpi_hist[-1]["firm_score"] * 100, 1) == 81.7
    assert round(b[1].kpi_hist[-1]["firm_score"] * 100, 1) == 49.6
    assert round(b[2].kpi_hist[-1]["firm_score"] * 100, 1) == 24.8
    with pytest.raises(DecisionError, match="does not include IT Powerhouse"):
        _known(old, [{"program": "executive_roadshow"}])
    assert "programs" not in _view(old, new_team(old, "old"))


def test_command_validation_max_two_duplicates_targets_and_budget():
    content = _content()
    command = CommandV1.model_validate(_program("executive_roadshow"))
    assert command.program == "executive_roadshow" and command.target is None
    unit_command = CommandV1.model_validate(_program("power_user_bootcamp", "operations"))
    assert unit_command.target == "operations"
    with pytest.raises(Exception):
        CommandV1.model_validate({"key": "program_bad", "op": "model_program"})
    decisions = model_decisions([command.model_dump(mode="python"), unit_command.model_dump(mode="python")])
    assert decisions == [
        {"program": "executive_roadshow"},
        {"program": "power_user_bootcamp", "target": "operations"},
    ]
    _known(content, decisions)
    # Unknown program, duplicate program, too many programs and bad targets are refused.
    with pytest.raises(DecisionError, match="not in this case's Powerhouse catalogue"):
        _known(content, [{"program": "made_up"}])
    with pytest.raises(DecisionError, match="only one|at most once"):
        _known(content, [{"program": "executive_roadshow"}, {"program": "executive_roadshow"}])
    with pytest.raises(DecisionError, match="at most 2 programs"):
        _known(content, [{"program": "executive_roadshow"}, {"program": "innovation_challenge"}, {"program": "industry_standards_group"}])
    with pytest.raises(DecisionError, match="takes no target"):
        _known(content, [{"program": "executive_roadshow", "target": "operations"}])
    with pytest.raises(DecisionError, match="choose a unit"):
        _known(content, [{"program": "power_user_bootcamp", "target": "nowhere"}])
    with pytest.raises(DecisionError, match="choose a go-live"):
        _known(content, [{"program": "process_redesign_sprint", "target": "nowhere"}])
    # A go-live target must be owned or planned this round.
    team = new_team(content, "t")
    with pytest.raises(DecisionError, match="needs a go-live"):
        apply_decisions(content, team, 1, [{"program": "process_redesign_sprint", "target": "sap"}])
    assert team.programs == [] and "program PB-01" not in team.spend_lines
    # A planned buy this round makes the target valid.
    apply_decisions(content, team, 1, [
        {"buy": "collab", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
        {"program": "process_redesign_sprint", "target": "collab"},
    ])
    assert team.programs == [{
        "program": "process_redesign_sprint", "target": "collab", "round": 1,
        "cost": 0.12, "effect_multiplier": 1.0,
    }]
    assert team.spend_lines["program PB-01"] == pytest.approx(0.12)
    # Program cost is one-off operating spend, not amortized capex.
    assert all("program" not in str(row[0]) for row in team.pending_capex)
    # Budget refusal leaves no program committed.
    broke = new_team(content, "broke")
    broke.budget_left = -content["budget_per_round"] - 0.5
    with pytest.raises(DecisionError, match="over budget"):
        apply_decisions(content, broke, 1, [{"program": "executive_roadshow"}])
    assert broke.programs == [] and "program PB-03" not in broke.spend_lines


def test_program_lifecycle_planned_active_expired_and_repeat_diminishing_returns():
    content = _content()
    section = new_section(content, ["one"])
    team = section.teams[0]
    records = []
    for round_number in range(1, 6):
        decisions = [{"program": "executive_roadshow"}]
        if round_number == 1:
            decisions.append({"buy": "collab", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"})
        records.append(run_round(section, round_number, [decisions])[0])
    assert [entry["effect_multiplier"] for entry in team.programs] == [1.0, 0.6, 0.36, 0.25, 0.25]
    assert team.spend_lines["program PB-03"] == pytest.approx(0.06 * 5)
    # Each purchase starts next round for two rounds, then expires.
    assert [row["status"] for row in records[0]["programs"] if row["code"] == "PB-03"] == ["planned"]
    assert [row["status"] for row in records[1]["programs"] if row["code"] == "PB-03"] == ["active", "planned"]
    assert [row["status"] for row in records[2]["programs"] if row["code"] == "PB-03"] == ["active", "active", "planned"]
    round4_statuses = [row["status"] for row in records[3]["programs"] if row["code"] == "PB-03"]
    assert "expired" in round4_statuses and "planned" in round4_statuses
    assert records[0]["programs"][0]["works_in"] == "Rounds 2–3"
    assert records[0]["why"]["programs"]["value"] == 0
    assert records[1]["why"]["programs"]["value"] >= 1
    # Planned entry becomes active at t+1 for one-round duration and expires after.
    section2 = new_section(content, ["two"])
    team2 = section2.teams[0]
    rec1 = run_round(section2, 1, [[
        {"buy": "collab", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
        {"program": "process_redesign_sprint", "target": "collab"},
    ]])[0]
    rec2 = run_round(section2, 2, [[]])[0]
    rec3 = run_round(section2, 3, [[]])[0]
    assert rec1["programs"][0]["status"] == "planned" and rec1["programs"][0]["applied"] is False
    assert rec2["programs"][0]["status"] == "active" and rec2["programs"][0]["applied"] is True
    assert rec3["programs"][0]["status"] == "expired" and rec3["programs"][0]["applied"] is False
    # Active program stays in state when the next round's sheet has no program command.
    assert len(team2.programs) == 1


def test_capture_and_adoption_modifiers_are_targeted_and_expire():
    content = _content()
    base = new_team(content, "base")
    for key in ("collab", "bi_olap", "siemens_mes"):
        _make_live(base, key)
    base_E, _ = effective_use(content, copy.deepcopy(base), 1)
    control = copy.deepcopy(base)
    effective_use(content, control, 1)
    # PB-01 capture boost only for the targeted go-live.
    p1 = copy.deepcopy(base)
    p1.programs = [_entry("process_redesign_sprint", "collab")]
    e1, _ = effective_use(content, p1, 1)
    assert e1["enterprise_collaboration"] > base_E["enterprise_collaboration"]
    assert e1["reporting_olap"] == pytest.approx(base_E["reporting_olap"])
    assert programs.capture_bonus(content, p1, 1, "collab") == pytest.approx(0.25)
    assert programs.capture_bonus(content, p1, 1, "bi_olap") == 0
    assert programs.capture_bonus(content, p1, 2, "collab") == 0  # expired after round 1
    # PB-02 unit target only boosts capture for systems serving that unit.
    p2 = copy.deepcopy(base)
    p2.programs = [_entry("decision_rights_workshop", "operations")]
    assert programs.capture_bonus(content, p2, 1, "siemens_mes") == pytest.approx(0.12)
    assert programs.capture_bonus(content, p2, 1, "bi_olap") == 0
    # PB-03 firm-wide adoption boost raises adoption for every live option.
    p3 = copy.deepcopy(base)
    p3.programs = [_entry("executive_roadshow", None)]
    e3, _ = effective_use(content, p3, 1)
    assert p3.adopt["collab"] > control.adopt["collab"]
    assert p3.adopt["bi_olap"] > control.adopt["bi_olap"]
    assert e3["enterprise_collaboration"] > base_E["enterprise_collaboration"]
    assert programs.adoption_bonus(content, p3, 1, "collab") == pytest.approx(0.08)
    assert programs.adoption_bonus(content, p3, 2, "collab") == pytest.approx(0.08)
    assert programs.adoption_bonus(content, p3, 3, "collab") == 0
    assert programs.adoption_bonus(content, p3, 4, "collab") == 0
    # PB-04 target unit raises adoption only for live systems serving that unit.
    p4 = copy.deepcopy(base)
    p4.programs = [_entry("power_user_bootcamp", "operations")]
    effective_use(content, p4, 1)
    assert p4.adopt["siemens_mes"] > control.adopt["siemens_mes"]
    assert p4.adopt["bi_olap"] == pytest.approx(control.adopt["bi_olap"])


def test_innovation_alignment_pb05_bounded_and_no_effect_reason_without_asset():
    content = _content()
    base = new_team(content, "base")
    base.objectives = ["innovation"]
    _make_live(base, "innovation_lab")
    _make_live(base, "collab")
    base_E, _ = effective_use(content, copy.deepcopy(base), 1)
    with_program = copy.deepcopy(base)
    with_program.programs = [_entry("innovation_challenge")]
    e_with, _ = effective_use(content, with_program, 1)
    assert e_with["digital_twin"] > base_E["digital_twin"]
    assert e_with["innovation_pipeline"] > base_E["innovation_pipeline"]
    assert e_with["enterprise_collaboration"] == pytest.approx(base_E["enterprise_collaboration"])
    assert programs.alignment_bonus(content, with_program, 1, "innovation_lab") == pytest.approx(0.08)
    assert programs.alignment_bonus(content, with_program, 1, "collab") == 0
    # No live innovation-aligned system -> no effect and an explicit reason.
    no_asset_base = new_team(content, "no_asset_base")
    _make_live(no_asset_base, "collab")
    base_no_E, _ = effective_use(content, copy.deepcopy(no_asset_base), 1)
    no_asset = copy.deepcopy(no_asset_base)
    no_asset.programs = [_entry("innovation_challenge")]
    e_no, _ = effective_use(content, no_asset, 1)
    assert e_no["enterprise_collaboration"] == pytest.approx(base_no_E["enterprise_collaboration"])
    rows = programs.rows_for_round(content, no_asset, 1)
    assert rows[0]["status"] == "active" and rows[0]["applied"] is False
    assert "No effect: no live innovation-aligned system" in rows[0]["effect_note"]


def test_college_partnership_lead_reduction_and_turnover_and_standards_effects():
    content = _content()
    team = new_team(content, "with")
    team.programs = [_entry("technical_college_partnership", round_number=0)]
    apply_decisions(content, team, 1, [
        {"buy": "netsuite", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
    ])
    assert content["options"]["netsuite"]["lead"] == 2
    assert team.golive["netsuite"] == 2  # 1 + (2 - 1), floor 1
    base = new_team(content, "base")
    apply_decisions(content, base, 1, [
        {"buy": "netsuite", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
    ])
    assert base.golive["netsuite"] == 3  # 1 + 2
    assert programs.hire_lead_reduction(content, team, 1) == 1
    # Floor 1: an option with lead 1 never drops below 1.
    low = new_team(content, "low")
    low.programs = [_entry("technical_college_partnership", round_number=0)]
    apply_decisions(content, low, 1, [
        {"buy": "collab", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
    ])
    assert low.golive["collab"] == 2
    # Turnover improves while active.
    sec = new_section(content, ["base", "with"])
    sec.teams = [new_team(content, "b"), new_team(content, "w")]
    sec.teams[1].programs = [_entry("technical_college_partnership", round_number=0)]
    rb, rw = run_round(sec, 1, [[], []])
    assert rw["K20_turnover"] < rb["K20_turnover"]
    assert rw["why"]["K20_turnover"]["program_delta"] == pytest.approx(-0.0015)
    # PB-08 improves visibility and halves ungoverned drift while active, then expires.
    sec2 = new_section(content, ["base", "std"])
    sec2.teams = [new_team(content, "b"), new_team(content, "s")]
    sec2.teams[1].programs = [_entry("industry_standards_group", round_number=0)]  # active t=1,2
    r1b, r1s = run_round(sec2, 1, [[], []])
    r2b, r2s = run_round(sec2, 2, [[], []])
    assert r1s["visibility"] > r1b["visibility"]
    assert r2s["visibility"] > r2b["visibility"]
    assert sec2.teams[1].err["item"] < sec2.teams[0].err["item"]
    r3b, r3s = run_round(sec2, 3, [[], []])
    assert r3s["visibility"] == pytest.approx(r3b["visibility"])
    assert programs.governance_drift_multiplier(content, sec2.teams[1], 3) == 1.0


def test_vendor_partner_prevents_risky_delivery_slip_and_boosts_capture():
    content = _content()
    # onprem is a build with risk M and lead 2; missing developer would normally slip to 3.
    base = new_team(content, "base")
    apply_decisions(content, base, 1, [
        {"buy": "onprem", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
    ])
    assert base.golive["onprem"] == 1 + 3
    with_program = new_team(content, "with")
    with_program.programs = [_entry("vendor_implementation_partner", "onprem", round_number=0)]
    apply_decisions(content, with_program, 1, [
        {"buy": "onprem", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
    ])
    assert with_program.golive["onprem"] == 1 + 2
    assert programs.risk_slip_mitigated(content, with_program, 1, "onprem") is True
    assert programs.risk_slip_mitigated(content, with_program, 1, "netsuite") is False
    assert programs.capture_bonus(content, with_program, 1, "onprem") == pytest.approx(0.20)
    # If target is not live yet while active, row explains the missing effect.
    not_live = new_team(content, "later")
    not_live.programs = [_entry("process_redesign_sprint", "collab", round_number=0)]
    rows = programs.rows_for_round(content, not_live, 1)
    assert rows[0]["applied"] is False and "not live yet" in rows[0]["effect_note"]


def test_repeat_multiplier_scales_active_effect_and_view_preview():
    content = _content()
    team = new_team(content, "t")
    team.programs = [_entry("executive_roadshow", None, round_number=0, multiplier=0.6)]
    _make_live(team, "collab")
    assert programs.adoption_bonus(content, team, 1, "collab") == pytest.approx(0.08 * 0.6)
    # View preview computes 0.60x when the program was bought once before.
    preview_team = new_team(content, "preview")
    preview_team.programs = [_entry("executive_roadshow", None, round_number=1, multiplier=1.0)]
    view = _view(content, preview_team, commands=[_program("executive_roadshow")], round_number=2)
    planned = view["programs"]["planned"][0]
    assert planned["effect_multiplier"] == pytest.approx(0.6)
    assert planned["effect_multiplier_text"] == "×0.60"
    assert "Bought before (1 prior)" in planned["repeat_note"]


def test_student_view_catalogue_plan_rows_budget_calendar_and_history():
    content = _content()
    team = new_team(content, "team1")
    opening = _view(content, team)
    pg = opening["programs"]
    assert len(pg["items"]) == 8
    assert pg["max_per_round"] == 2 and pg["planned_count"] == 0 and pg["remaining_slots"] == 2
    assert pg["max_per_round_text"] == "Programs this round: 0 of 2"
    assert {row["code"] for row in pg["items"]} == {f"PB-0{i}" for i in range(1, 9)}
    assert [row["key"] for row in pg["categories"]] == ["organizational", "managerial", "social"]
    assert len(pg["target_options"]["unit"]) == 9
    unit_labels = {row["key"]: row["label"] for row in pg["target_options"]["unit"]}
    assert unit_labels["operations"] == "Operations"
    assert pg["target_options"]["golive"] == []
    assert pg["calendar"] == [] and pg["rows"] == []
    # Planned firm-wide program costs this round's budget and creates a derived calendar event.
    planned_view = _view(content, team, commands=[_program("executive_roadshow")])
    pg = planned_view["programs"]
    assert pg["planned_count"] == 1 and pg["remaining_slots"] == 1
    assert pg["planned_cost"] == pytest.approx(0.06)
    assert pg["max_per_round_text"] == "Programs this round: 1 of 2"
    assert planned_view["budget"]["after_decisions"] == pytest.approx(planned_view["budget"]["available"] - 60000)
    row = pg["rows"][0]
    assert row["code"] == "PB-03" and row["status"] == "planned" and row["cancelable"] is True
    assert row["target_text"] == "Firm-wide" and row["works_in"] == "Rounds 2–3"
    assert pg["calendar"][0]["title"] == "Town hall: why Quellis is changing its systems"
    assert "Canteen, head office" == pg["calendar"][0]["place"]
    assert "Operations" in pg["calendar"][0]["invited"]
    assert "non-scoring" in pg["calendar"][0]["note"]
    # Planned buy + program targeting that go-live appears in the real target options.
    buy = {"key": "buy_collab", "op": "model_buy", "option": "collab", "rollout": "basic", "train": 1.0,
           "licences": 1.0, "cutover": "bigbang"}
    target_view = _view(content, team, commands=[buy, _program("process_redesign_sprint", "collab")])
    pg = target_view["programs"]
    assert pg["target_options"]["golive"] == [{"key": "collab", "label": "Collaboration and email suite"}]
    row = pg["planned"][0]
    assert row["target_text"] == "Collaboration and email suite"
    assert row["works_in"] == "Round 2"
    assert pg["calendar"][0]["title"] == "Process redesign workshop"
    # After a round closes the program appears active in history and in the next view.
    section = new_section(content, ["team1"])
    section.teams[0].programs = []
    rec = run_round(section, 1, [[{"program": "executive_roadshow"}]])[0]
    after = _view(content, section.teams[0], history=[(1, rec)], round_number=2)
    assert after["history"][0]["programs"][0]["status"] == "planned"
    assert after["programs"]["owned"][0]["status"] == "active"
    assert after["programs"]["active_count"] == 1
    # Active rows cannot be cancelled; only planned current-round rows are cancelable.
    assert after["programs"]["owned"][0]["cancelable"] is False
    assert after["programs"]["calendar"][0]["phase"] == "active"
    # Raw keys never leak into student-facing labels.
    visible = " ".join(
        [pg["intro"], pg["note"]] + [row["name"] for row in pg["items"]]
        + [row["effect_label"] for row in pg["items"]]
        + [row["status_label"] for row in pg["rows"]]
    )
    assert "pb_0" not in visible.lower() and "process_redesign_sprint" not in visible


def test_service_saves_cancels_and_closes_program_command(tmp_path):
    pack = load_runtime_pack(PACK_080)
    engine = _base_engine(tmp_path / "programs.db")
    TransformationRoundV1.__table__.create(engine)
    service = SimulationService(engine, pack)
    service.initialize(1, 1, "cost_leadership")

    def patch(commands):
        return SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})

    # Save then cancel before the round closes: no program and no cost after advance.
    view = service.patch_sheet(1, 1, 1, 0, patch([_program("executive_roadshow")]))
    assert view.revision == 1
    view = service.patch_sheet(1, 1, 1, view.revision, patch([]))
    locked = service.lock(1, 1, 1, view.revision).locked_revision
    service.advance(1, 1, 1, locked)
    with Session(engine) as session:
        row = session.get(TransformationRoundV1, (1, 1))
        state = row.state["teams"]["1"]
        record = row.results["1"]["record"]
        assert state["programs"] == []
        assert "program PB-03" not in state["spend_lines"]
        assert "programs" not in record
    engine.dispose()

    # A fresh database: saved program is paid once and recorded as planned.
    engine2 = _base_engine(tmp_path / "programs2.db")
    TransformationRoundV1.__table__.create(engine2)
    service2 = SimulationService(engine2, pack)
    service2.initialize(1, 1, "cost_leadership")
    view = service2.patch_sheet(1, 1, 1, 0, patch([_program("executive_roadshow"), _program("power_user_bootcamp", "operations")]))
    locked = service2.lock(1, 1, 1, view.revision).locked_revision
    service2.advance(1, 1, 1, locked)
    with Session(engine2) as session:
        row = session.get(TransformationRoundV1, (1, 1))
        state = row.state["teams"]["1"]
        record = row.results["1"]["record"]
        assert state["programs"] == [
            {"program": "executive_roadshow", "target": None, "round": 1, "cost": 0.06, "effect_multiplier": 1.0},
            {"program": "power_user_bootcamp", "target": "operations", "round": 1, "cost": 0.08, "effect_multiplier": 1.0},
        ]
        assert state["spend_lines"]["program PB-03"] == pytest.approx(0.06)
        assert [row["status"] for row in record["programs"]] == ["planned", "planned"]
        assert record["programs"][1]["target_text"] == "Operations"
        assert record["why"]["programs"]["value"] == 0
        restored = team_from_json(team_to_json(team_from_json(state)))
        assert restored.programs == state["programs"]
    engine2.dispose()
