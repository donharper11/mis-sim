"""Pack 0.8.0 C16-8: Chapter 4 ethics and social challenge bank and deterministic engine."""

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
from app.transformation import challenges  # noqa: E402
from app.transformation.model import (  # noqa: E402
    DecisionError,
    _check_challenges,
    apply_decisions,
    check_content,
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


def _view(content, team, commands=None, history=None, round_number=1):
    return build_student_view(
        content, round_number=round_number, revision=0, locked=False,
        commands=commands or [], team=team, history=history or [],
        unit_labels={unit: unit.replace("_", " ").title() for unit in content["units"]},
    )


def _resp(challenge, choice, note=None):
    item = {"challenge": challenge, "choice": choice}
    if note is not None:
        item["note"] = note
    return {"challenge_response": item}


def _command(challenge, choice, note=None):
    command = {
        "key": f"challenge_{challenge}"[:48],
        "op": "model_challenge_response",
        "challenge": challenge,
        "choice": choice,
    }
    if note is not None:
        command["note"] = note
    return command


def _sim(content, team, round_number, decisions):
    section = new_section(content, [team.name])
    section.teams = [team]
    return run_round(section, round_number, [decisions])[0]


def test_bank_schema_coverage_tradeoffs_and_validation():
    old, new = load_content(PACK_070), _content()
    assert "challenges" not in old
    bank = new["challenges"]
    assert set(bank["dimensions"]) == set(challenges.DIMENSION_KEYS)
    rows = bank["challenges"]
    assert len(rows) == 13
    per_round = {rnd: 0 for rnd in range(1, 11)}
    used = set()
    for row in rows:
        per_round[row["round"]] += 1
        used.add(row["moral_dimension"])
        assert "Ch 4" in row["chapter"] and row["linked_chapter"]
        assert row["management_level"] in challenges.LEVEL_KEYS
        assert row["facts"] and row["source_refs"]
        assert len(row["responses"]) >= 2
        paid = free = False
        for choice in row["responses"]:
            effects = choice["effects"]
            assert effects and choice["tradeoff"] and choice["effect_text"]
            if float(effects.get("cost") or 0) > 0 or int(effects.get("delay_rounds") or 0) > 0:
                paid = True
            else:
                free = True
        assert paid and free, f"{row['id']} needs both paid/delayed and cost-free tradeoffs"
    assert sorted(per_round.items()) == [(rnd, 1 if rnd not in (3, 7, 9) else 2) for rnd in range(1, 11)]
    assert used == set(challenges.DIMENSION_KEYS)
    check_content(new)
    # Structural validation rejects missing coverage, rounds, options, effects and tradeoffs.
    broken = copy.deepcopy(new)
    broken["challenges"]["challenges"] = [row for row in broken["challenges"]["challenges"] if row["moral_dimension"] != "system_quality"]
    broken["challenges"]["dimensions"]["system_quality"] = new["challenges"]["dimensions"]["system_quality"]
    with pytest.raises(ValueError, match="cover every moral dimension"):
        _check_challenges(broken)
    broken = copy.deepcopy(new)
    broken["challenges"]["challenges"][0]["round"] = 11
    with pytest.raises(ValueError, match="between 1 and 10"):
        _check_challenges(broken)
    broken = copy.deepcopy(new)
    broken["challenges"]["challenges"].append(copy.deepcopy(broken["challenges"]["challenges"][2]))
    broken["challenges"]["challenges"][-1]["id"] = "extra_same_round"
    with pytest.raises(ValueError, match="1 to 2 challenges"):
        _check_challenges(broken)
    broken = copy.deepcopy(new)
    broken["challenges"]["challenges"][0]["responses"][0]["effects"]["kpi_effects"]["K99_fake"] = 0.1
    with pytest.raises(ValueError, match="unknown KPI"):
        _check_challenges(broken)
    broken = copy.deepcopy(new)
    broken["challenges"]["challenges"][0]["responses"][0]["effects"]["error_adjust"] = {"ghost": 0.01}
    with pytest.raises(ValueError, match="unknown entity"):
        _check_challenges(broken)
    broken = copy.deepcopy(new)
    broken["challenges"]["challenges"][0]["responses"][0]["effects"]["cost"] = -0.01
    with pytest.raises(ValueError, match="cost must be between"):
        _check_challenges(broken)
    broken = copy.deepcopy(new)
    broken["challenges"]["challenges"][0]["responses"][0]["effects"] = {}
    with pytest.raises(ValueError, match="needs deterministic effects"):
        _check_challenges(broken)
    broken = copy.deepcopy(new)
    broken["challenges"]["challenges"][0]["responses"] = broken["challenges"]["challenges"][0]["responses"][:1]
    with pytest.raises(ValueError, match="2 to 4 response"):
        _check_challenges(broken)
    broken = copy.deepcopy(new)
    broken["challenges"]["challenges"][0]["chapter"] = "Ch 6"
    with pytest.raises(ValueError, match="must include Ch 4"):
        _check_challenges(broken)
    broken = copy.deepcopy(new)
    for response in broken["challenges"]["challenges"][0]["responses"]:
        response["effects"]["cost"] = 0.01
        response["effects"].pop("delay_rounds", None)
    with pytest.raises(ValueError, match="cost-free alternative"):
        _check_challenges(broken)


def test_neutral_parity_070_isolation_and_command_validation():
    old, new = load_content(PACK_070), _content()
    a, b = run_scripts(old, ["competent", "median", "negligent"]).teams, run_scripts(new, ["competent", "median", "negligent"]).teams
    for left, right in zip(a, b):
        assert left.rows == right.rows
        assert left.spend_lines == right.spend_lines
        assert all("challenges" not in row for row in right.kpi_hist)
        assert all("challenges" not in row for row in left.kpi_hist)
    assert [round(team.kpi_hist[-1]["firm_score"] * 100, 1) for team in b] == [81.7, 49.6, 24.8]
    with pytest.raises(DecisionError, match="does not include ethics and social challenges"):
        _known(old, [_resp("privacy_cameras_line2", "privacy_first")])
    assert "challenges" not in _view(old, new_team(old, "old"))
    command = CommandV1.model_validate(_command("privacy_cameras_line2", "privacy_first", "note"))
    assert command.challenge == "privacy_cameras_line2" and command.choice == "privacy_first"
    with pytest.raises(Exception):
        CommandV1.model_validate({"key": "challenge_bad", "op": "model_challenge_response", "challenge": "x"})
    mapped = model_decisions([_command("privacy_cameras_line2", "privacy_first", "note")])
    assert mapped == [{"challenge_response": {"challenge": "privacy_cameras_line2", "choice": "privacy_first", "note": "note"}}]
    _known(new, mapped)


def test_response_validation_atomicity_and_notes_are_nonscoring():
    content = _content()
    team = new_team(content, "atomic")
    before = copy.deepcopy(team)
    with pytest.raises(DecisionError, match="not in this case's challenge bank"):
        apply_decisions(content, team, 1, [_resp("no_such", "x")])
    with pytest.raises(DecisionError, match="choose one of the offered"):
        apply_decisions(content, team, 1, [_resp("privacy_cameras_line2", "no_such")])
    with pytest.raises(DecisionError, match="has not arrived yet"):
        apply_decisions(content, team, 1, [_resp("ai_hiring_screening", "audit_and_human_review")])
    with pytest.raises(DecisionError, match="at most 400"):
        apply_decisions(content, team, 1, [_resp("privacy_cameras_line2", "privacy_first", "x" * 401)])
    with pytest.raises(DecisionError, match="only one response per challenge"):
        apply_decisions(content, team, 1, [
            _resp("privacy_cameras_line2", "privacy_first"),
            _resp("privacy_cameras_line2", "limited_analytics"),
        ])
    assert team.challenge_responses == {} and team.spend_lines == {}
    assert team.err == before.err
    probe = new_team(content, "probe")
    probe_before = copy.deepcopy(probe)
    with pytest.raises(DecisionError, match="not in this case's challenge bank"):
        apply_decisions(content, probe, 1, [_resp("ghost", "x")])
    assert probe.challenge_responses == {} and probe.spend_lines == {} and probe.err == probe_before.err
    assert probe.budget_left == pytest.approx(probe_before.budget_left + content["budget_per_round"])
    with pytest.raises(DecisionError, match="at most 400"):
        _known(content, [_resp("privacy_cameras_line2", "privacy_first", "x" * 401)])
    # Notes are stored as narration only and never change effects or scores.
    a, b = new_team(content, "a"), new_team(content, "b")
    rec_a = _sim(content, a, 1, [_resp("privacy_cameras_line2", "privacy_first", "our note")])
    rec_b = _sim(content, b, 1, [_resp("privacy_cameras_line2", "privacy_first", "different words")])
    assert a.challenge_responses["privacy_cameras_line2"]["note"] == "our note"
    assert rec_a["challenges"][0]["note"] == "our note"
    for key in ("NPS", "K20_turnover", "firm_score", "revenue", "operating_profit"):
        assert math.isclose(rec_a[key], rec_b[key], rel_tol=1e-12, abs_tol=1e-12), key
    assert a.spend_lines == b.spend_lines
    # Once answered, a challenge cannot be answered again in a later round.
    with pytest.raises(DecisionError, match="already answered in round 1"):
        apply_decisions(content, a, 2, [_resp("privacy_cameras_line2", "full_facial_recognition")])
    # An ignored challenge creates no record rows and no effects (neutral parity).
    ignored = new_team(content, "ignored")
    rec = _sim(content, ignored, 1, [])
    assert "challenges" not in rec and "challenges" not in rec["why"]
    assert ignored.challenge_responses == {}


def test_cost_nps_turnover_and_real_kpi_effects_round1_and_round10():
    content = _content()
    team = new_team(content, "privacy")
    control = new_team(content, "control")
    rec = _sim(content, team, 1, [_resp("privacy_cameras_line2", "privacy_first")])
    base = _sim(content, control, 1, [])
    assert team.spend_lines["challenge privacy_cameras_line2"] == pytest.approx(0.015)
    assert rec["NPS"] - base["NPS"] == 3
    assert rec["why"]["NPS"]["challenge_delta"] == pytest.approx(3.0)
    assert rec["K20_turnover"] - base["K20_turnover"] == pytest.approx(-0.001)
    assert rec["why"]["K20_turnover"]["challenge_delta"] == pytest.approx(-0.001)
    row = rec["challenges"][0]
    assert row["id"] == "privacy_cameras_line2" and row["chapter"] == "Ch 4 + Ch 2"
    assert row["moral_dimension"] == "information_rights_privacy"
    assert row["dimension_label"] == "Information rights & privacy"
    assert row["response"] == "privacy_first" and row["cost_text"] == "$0.015M"
    assert row["applied"]["cost"] == pytest.approx(0.015)
    assert row["applied"]["kpi_effects"] == {"K20_turnover": -0.001}
    assert row["applied"]["nps_delta"] == 3.0
    assert rec["why"]["challenges"]["value"] == 1
    assert rec["why"]["challenges"]["inputs"][0]["dimension"] == "information_rights_privacy"
    # A free response has real negative effects and no charge.
    free_team = new_team(content, "free")
    free_rec = _sim(content, free_team, 1, [_resp("privacy_cameras_line2", "full_facial_recognition")])
    free_base = _sim(content, new_team(content, "free_ctrl"), 1, [])
    assert "challenge privacy_cameras_line2" not in free_team.spend_lines
    assert free_rec["NPS"] - free_base["NPS"] == -4
    assert free_rec["K20_turnover"] - free_base["K20_turnover"] == pytest.approx(0.002)
    assert free_rec["challenges"][0]["cost_text"] == "No direct cost"
    # Multi-KPI/NPS round 10 response: full disclosure.
    disc = _sim(content, new_team(content, "disc"), 10, [_resp("audit_findings_disclosure", "full_disclosure")])
    disc_ctrl = _sim(content, new_team(content, "disc_ctrl"), 10, [])
    assert disc["NPS"] - disc_ctrl["NPS"] == 3
    assert disc["K16_close_days"] - disc_ctrl["K16_close_days"] == pytest.approx(0.3)
    assert disc["K13_recv_err"] - disc_ctrl["K13_recv_err"] == pytest.approx(-0.005)
    disc_row = disc["challenges"][0]
    assert disc_row["chapter"] == "Ch 4 + Ch 6" and disc_row["moral_dimension"] == "accountability_control"
    assert disc_row["applied"]["kpi_effects"] == {"K16_close_days": 0.3, "K13_recv_err": -0.005}
    assert disc_row["note"] == ""
    # Two challenges in round 3 combine in one record.
    pair = new_team(content, "pair")
    pair_rec = _sim(content, pair, 3, [
        _resp("customer_meter_data", "opt_in_consent"),
        _resp("open_source_licence", "open_source_module"),
    ])
    assert pair.spend_lines["challenge customer_meter_data"] == pytest.approx(0.01)
    assert pair.spend_lines["challenge open_source_licence"] == pytest.approx(0.004)
    assert len(pair_rec["challenges"]) == 2
    assert pair_rec["why"]["challenges"]["value"] == 2
    assert {row["id"] for row in pair_rec["challenges"]} == {"customer_meter_data", "open_source_licence"}
    assert pair_rec["why"]["K16_close_days"]["challenge_delta"] == pytest.approx(0.2)
    assert pair_rec["why"]["service"]["challenge_delta"] == pytest.approx(0.01)


def test_error_adjust_adoption_delta_and_delay_rounds_are_real():
    content = _content()
    # Error adjustment: buried notice raises customer data error; capped by pack ceiling.
    team = new_team(content, "errors")
    control = new_team(content, "errors_ctrl")
    rec = _sim(content, team, 3, [_resp("customer_meter_data", "buried_notice")])
    ctrl_rec = _sim(content, control, 3, [])
    assert team.err["customer"] - control.err["customer"] == pytest.approx(0.015)
    row = rec["challenges"][0]
    assert row["error_adjust"]["customer"] == pytest.approx(0.015)
    assert ctrl_rec["DQ_index"] > rec["DQ_index"]
    # Closed-loop recycling lowers item error.
    item_team = new_team(content, "items")
    item_before = item_team.err["item"]
    _sim(content, item_team, 9, [_resp("battery_scrap_recycling", "closed_loop")])
    assert item_team.err["item"] < item_before
    # Adoption delta: advisory patch lowers adopted live system use before effective_use.
    adopt = new_team(content, "adopt")
    adopt.golive["integration"] = 1
    adopt.buy["integration"] = {"buy": "integration", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"}
    adopt.adopt["integration"] = 0.5
    apply_decisions(content, adopt, 4, [_resp("firmware_release_quality", "advisory_patch")])
    assert adopt.adopt["integration"] == pytest.approx(0.495)
    rec = _sim(content, adopt, 4, [])
    row = rec["challenges"][0]
    assert row["adoption_delta"] == pytest.approx(-0.005) and row["adoption_systems"] == 1
    assert rec["challenges"][0]["response"] == "advisory_patch"
    # Clamp at zero when adopted use is very small.
    low = new_team(content, "low")
    low.golive["integration"] = 1
    low.buy["integration"] = {"buy": "integration", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"}
    low.adopt["integration"] = 0.002
    apply_decisions(content, low, 4, [_resp("firmware_release_quality", "ship_as_is")])
    assert low.adopt["integration"] == 0.0
    # Delay rounds: legal review slips planned releases, not live systems; platform pending follows.
    delay = new_team(content, "delay")
    delay.golive["integration"] = 1  # already live: must not be delayed
    delay.promised["integration"] = 1
    delay.buy["integration"] = {"buy": "integration", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"}
    apply_decisions(content, delay, 3, [
        {"buy": "onprem", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
        _resp("open_source_licence", "replace_after_review"),
    ])
    assert delay.golive["integration"] == 1
    assert delay.golive["onprem"] > 3
    promised = delay.promised["onprem"]
    delayed_go_live = delay.golive["onprem"]
    # apply_decisions only once here; compare a control team's planned onprem go-live.
    control = new_team(content, "delay_ctrl")
    apply_decisions(content, control, 3, [
        {"buy": "onprem", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
    ])
    assert delay.golive["onprem"] == control.golive["onprem"] + 1
    assert promised == control.promised["onprem"] + 1
    assert delay.spend_lines["challenge open_source_licence"] == pytest.approx(0.012)
    rec = _sim(content, new_team(content, "delay_rec"), 3, [
        {"buy": "onprem", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
        _resp("open_source_licence", "replace_after_review"),
    ])
    row = rec["challenges"][0]
    assert row["delay_rounds"] == 1 and "onprem" in row["delayed_systems"]


def test_view_pending_answered_counts_history_and_070_isolation():
    content = _content()
    team = new_team(content, "view")
    view = _view(content, team, round_number=1)
    bank = view["challenges"]
    assert len(bank["dimensions"]) == 7
    assert bank["open_count"] == 1 and bank["pending_count"] == 0 and bank["answered_count"] == 0
    assert [row["id"] for row in bank["challenges"]] == ["privacy_cameras_line2"]
    row = bank["challenges"][0]
    assert row["status"] == "open" and row["chapter"] == "Ch 4 + Ch 2"
    assert row["dimension_label"] == "Information rights & privacy" and row["level_label"] == "Operational"
    assert len(row["responses"]) == 3 and all(r["tradeoff"] and r["effect_text"] for r in row["responses"])
    assert row["responses"][0]["cost_text"] == "$0.015M"
    pending_view = _view(content, team, commands=[_command("privacy_cameras_line2", "privacy_first", "why")], round_number=1)
    pending = pending_view["challenges"]
    assert pending["pending_count"] == 1 and pending["open_count"] == 0
    pending_row = pending["challenges"][0]
    assert pending_row["status"] == "pending" and pending_row["response"]["choice"] == "privacy_first"
    assert "when the round closes" in pending_row["response"]["status_text"]
    # Round 3 has four arrived challenges (1 each R1/R2 + 2 in R3), one open/answered mix.
    apply_decisions(content, team, 1, [_resp("privacy_cameras_line2", "privacy_first")])
    _sim(content, team, 1, [])
    r3_view = _view(content, new_team(content, "v3"), round_number=3)["challenges"]
    assert [row["id"] for row in r3_view["challenges"]] == [
        "privacy_cameras_line2", "ai_hiring_screening", "customer_meter_data", "open_source_licence",
    ]
    assert r3_view["open_count"] == 4
    # After answering at round 1, the challenge shows answered and is sorted after open ones.
    answered_view = _view(content, team, round_number=2)["challenges"]
    answered_row = next(row for row in answered_view["challenges"] if row["id"] == "privacy_cameras_line2")
    assert answered_row["status"] == "answered" and answered_row["response"]["pending"] is False
    assert answered_view["answered_count"] == 1 and answered_view["open_count"] == 1
    # History carries chapter-tagged challenge outcomes; neutral rounds do not.
    rec = _sim(content, new_team(content, "hist"), 1, [_resp("privacy_cameras_line2", "limited_analytics")])
    hist_view = _view(content, new_team(content, "hist2"), history=[(1, rec)], round_number=2)
    assert hist_view["history"][0]["challenges"][0]["chapter"] == "Ch 4 + Ch 2"
    assert hist_view["history"][0]["challenges"][0]["response_label"] == "Limited motion analytics with review"
    assert "challenges" not in _view(load_content(PACK_070), new_team(load_content(PACK_070), "old"))


def test_service_persists_challenge_response_and_round_record(tmp_path):
    pack = load_runtime_pack(PACK_080)
    engine = _base_engine(tmp_path / "challenges.db")
    TransformationRoundV1.__table__.create(engine)
    service = SimulationService(engine, pack)
    service.initialize(1, 1, "cost_leadership")

    def patch(commands):
        return SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})

    view = service.patch_sheet(1, 1, 1, 0, patch([_command("privacy_cameras_line2", "privacy_first", "board note")]))
    assert view.revision == 1
    locked = service.lock(1, 1, 1, view.revision).locked_revision
    service.advance(1, 1, 1, locked)
    with Session(engine) as session:
        row = session.get(TransformationRoundV1, (1, 1))
        state = row.state["teams"]["1"]
        record = row.results["1"]["record"]
        assert state["challenge_responses"]["privacy_cameras_line2"]["choice"] == "privacy_first"
        assert state["challenge_responses"]["privacy_cameras_line2"]["note"] == "board note"
        assert state["spend_lines"]["challenge privacy_cameras_line2"] == pytest.approx(0.015)
        assert record["challenges"][0]["id"] == "privacy_cameras_line2"
        assert record["challenges"][0]["chapter"] == "Ch 4 + Ch 2"
        assert record["why"]["NPS"]["challenge_delta"] == 3.0
        assert record["why"]["challenges"]["value"] == 1
        restored = team_from_json(team_to_json(team_from_json(state)))
        assert restored.challenge_responses == state["challenge_responses"]
    engine.dispose()
