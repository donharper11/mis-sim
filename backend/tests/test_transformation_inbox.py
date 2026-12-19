"""Pack 0.8.0 C16-5: Chapter 2 management levels, authored Inbox requests and personas."""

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
from app.transformation import inbox  # noqa: E402
from app.transformation.model import (  # noqa: E402
    DecisionError,
    _check_inbox,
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


def _labels(content):
    return {unit: unit.replace("_", " ").title() for unit in content["units"]}


def _view(content, team, commands=None, history=None, round_number=1):
    return build_student_view(
        content, round_number=round_number, revision=0, locked=False,
        commands=commands or [], team=team, history=history or [], unit_labels=_labels(content),
    )


def _response(request, choice, note=None):
    command = {"key": f"request_{request}", "op": "model_request_response", "request": request, "choice": choice}
    if note is not None:
        command["note"] = note
    return command


def test_pack_080_inbox_schema_roster_levels_and_070_untouched():
    old, new = load_content(PACK_070), _content()
    assert "inbox" not in old
    block = new["inbox"]
    assert set(block["levels"]) == {"operational", "tactical", "strategic"}
    assert [block["levels"][key]["system_role"] for key in ("operational", "tactical", "strategic")] == ["TPS", "MIS / DSS", "ESS"]
    # Persona level metadata aligns one-for-one with the casepack persona roster.
    pack = load_runtime_pack(PACK_080)
    roster = {persona.key for persona in pack.casepack.personas}
    assert set(block["personas"]) == roster
    for persona in pack.casepack.personas:
        meta = block["personas"][persona.key]
        assert persona.management_level == meta["management_level"]
        assert persona.unit == meta["unit"] and persona.function == meta["function"]
        assert persona.communication_style == meta["communication_style"]
        assert persona.ground_facts == meta["ground_facts"]
    old_pack = load_runtime_pack(PACK_070)
    assert old_pack.pack_digest == "76422d01b54d70b68275b5345090712426468786fd49d8b6793de4253fcc85d3"
    assert all(
        persona.management_level is None and persona.ground_facts is None
        for persona in old_pack.casepack.personas
    )
    for key, row in block["personas"].items():
        assert row["management_level"] in {"operational", "tactical", "strategic"}
        assert row["name"] and row["role"] and row["unit"] and row["function"] and row["communication_style"]
        assert row["ground_facts"] and all(isinstance(fact, str) and fact for fact in row["ground_facts"])
    assert {key: row["management_level"] for key, row in block["personas"].items()} == {
        "tom_becker": "operational", "ana_petrova": "operational", "ines_moreau": "operational",
        "grace_liu": "tactical", "linecraft_vendor": "tactical", "dana_okafor": "tactical",
        "victor_hale": "strategic", "helen_brandt": "strategic",
    }
    # Optional 0.8 persona metadata must be absent from 0.7 canonical dumps regardless of
    # pydantic version (the production image pins pydantic 2.10, which lacks exclude_if).
    optional = {"management_level", "unit", "function", "communication_style", "ground_facts"}
    for persona in old_pack.casepack.personas:
        dumped = persona.model_dump(mode="json", exclude_none=False)
        assert not (optional & set(dumped)), dumped
    nested = old_pack.casepack.model_dump(mode="json", exclude_none=False)
    for persona in nested["personas"]:
        assert not (optional & set(persona)), persona
    for persona in pack.casepack.personas:
        dumped = persona.model_dump(mode="json", exclude_none=False)
        assert optional <= set(dumped), dumped
    requests = block["requests"]
    assert len(requests) == 10
    assert sorted(row["round"] for row in requests) == list(range(1, 11))
    assert {row["level"] for row in requests} == {"operational", "tactical", "strategic"}
    assert len({row["key"] for row in requests}) == 10
    for row in requests:
        assert row["persona"] in block["personas"]
        assert row["title"] and row["prompt"] and row["facts"]
        assert len(row["choices"]) == 3
        assert len({choice["key"] for choice in row["choices"]}) == 3
        for choice in row["choices"]:
            assert choice["label"] and choice["detail"] and choice["effect_text"]
            assert set(choice["effects"]) <= {"cost", "error_adjust", "kpi_effects"}
            assert 0 <= choice["effects"].get("cost", 0) <= 0.2
            for kpi in choice["effects"].get("kpi_effects", {}):
                assert kpi in new["kpis"]["rules"]
    # Validation catches broken authored content.
    broken = copy.deepcopy(new)
    broken["inbox"]["requests"] = [row for row in broken["inbox"]["requests"] if row["level"] != "strategic"]
    with pytest.raises(ValueError, match="every management level"):
        _check_inbox(broken)
    broken = copy.deepcopy(new)
    broken["inbox"]["requests"][0]["persona"] = "nobody"
    with pytest.raises(ValueError, match="unknown persona"):
        _check_inbox(broken)
    broken = copy.deepcopy(new)
    broken["inbox"]["requests"][0]["choices"][0]["effects"]["kpi_effects"] = {"K99_fake": 0.1}
    with pytest.raises(ValueError, match="invalid KPI effect"):
        _check_inbox(broken)
    broken = copy.deepcopy(new)
    broken["inbox"]["requests"][0]["choices"][0]["effects"]["cost"] = 9
    with pytest.raises(ValueError, match="cost must be"):
        _check_inbox(broken)
    check_content(new)


def test_neutral_080_parity_with_070_and_no_inbox_effects_without_responses():
    old, new = load_content(PACK_070), _content()
    a, b = run_scripts(old, ["competent", "median", "negligent"]).teams, run_scripts(new, ["competent", "median", "negligent"]).teams
    for left, right in zip(a, b):
        for key in ("rev", "gm", "op", "spend", "budget_left", "inv", "fill", "churn_prev", "last_demand", "last_order"):
            assert math.isclose(getattr(left, key), getattr(right, key), rel_tol=1e-11, abs_tol=1e-11), (left.name, key)
        assert left.rows == right.rows
        assert left.spend_lines == right.spend_lines
        assert all(row.get("request_responses") == [] for row in right.kpi_hist)
        assert all("request_responses" not in row for row in left.kpi_hist)
        assert all(not row["why"].get("request_responses") for row in right.kpi_hist)
    assert round(b[0].kpi_hist[-1]["firm_score"] * 100, 1) == 81.7
    assert round(b[1].kpi_hist[-1]["firm_score"] * 100, 1) == 49.6
    assert round(b[2].kpi_hist[-1]["firm_score"] * 100, 1) == 24.8
    # 070 has no inbox view and rejects the command.
    view_old = _view(old, new_team(old, "old"))
    assert "inbox" not in view_old
    with pytest.raises(DecisionError, match="does not include Inbox"):
        _known(old, [{"request_response": {"request": "stock_count_mismatch", "choice": "recount_tonight"}}])


def test_student_view_shows_arrived_requests_by_level_and_hides_future_rounds():
    content = _content()
    team = new_team(content, "team1")
    opening = _view(content, team, round_number=1)["inbox"]
    assert opening["total_count"] == 1 and opening["open_count"] == 1 and opening["pending_count"] == 0
    assert [row["key"] for row in opening["requests"]] == ["stock_count_mismatch"]
    request = opening["requests"][0]
    assert request["level"] == "operational" and request["system_role"] == "TPS"
    assert request["status"] == "open"
    assert request["persona_name"] == "Tom Becker" and request["persona_role"] == "Outbound Logistics Manager"
    assert len(request["choices"]) == 3
    assert [choice["cost_text"] for choice in request["choices"]] == ["$0.02M", "$0.05M", "No direct cost"]
    counts = {row["key"]: row for row in opening["levels"]}
    assert counts["operational"]["total_count"] == 1 and counts["tactical"]["total_count"] == 0
    assert len(opening["personas"]) == 8
    assert {row["management_level"] for row in opening["personas"]} == {"operational", "tactical", "strategic"}
    assert opening["personas"][0]["level_label"] in {"Operational", "Tactical", "Strategic"}

    # By round 10 every round request has arrived and all three levels are represented.
    final = _view(content, team, round_number=10)["inbox"]
    assert final["total_count"] == 10 and final["open_count"] == 10
    assert {row["level"] for row in final["requests"]} == {"operational", "tactical", "strategic"}
    assert sorted(row["round"] for row in final["requests"]) == list(range(1, 11))
    assert all(row["status"] == "open" for row in final["requests"])

    # Pending response is visible before round close and shows cost in the trial budget.
    pending_view = _view(content, team, commands=[_response("stock_count_mismatch", "recount_tonight", "dock will recount")])
    pending = pending_view["inbox"]
    assert pending["total_count"] == 1 and pending["open_count"] == 0 and pending["pending_count"] == 1
    row = pending["requests"][0]
    assert row["status"] == "pending" and row["response"]["pending"] is True
    assert row["response"]["choice_label"] == "Recount the two bins tonight"
    assert "applies when round 1 closes" in row["status_text"]
    assert "$0.02M" in pending_view["budget"]["available_text"] or pending_view["budget"]["available"] > 0
    assert pending_view["budget"]["after_decisions"] < pending_view["budget"]["available"]

    # After the round closes, the answered request is marked answered and round 2 arrives open.
    section = new_section(content, ["team1"])
    section.teams[0].request_responses = {}
    rec = run_round(section, 1, [[{"request_response": {"request": "stock_count_mismatch", "choice": "recount_tonight"}}]])[0]
    after = _view(content, section.teams[0], history=[(1, rec)], round_number=2)["inbox"]
    statuses = {row["key"]: row["status"] for row in after["requests"]}
    assert statuses == {"stock_count_mismatch": "answered", "margin_variance_report": "open"}
    answered = next(row for row in after["requests"] if row["key"] == "stock_count_mismatch")
    assert answered["response"]["round"] == 1 and answered["response"]["choice"] == "recount_tonight"
    assert after["answered_count"] == 1 and after["open_count"] == 1


def test_structured_response_drives_cost_data_error_kpi_and_round_record():
    content = _content()
    plain = new_team(content, "plain")
    response = new_team(content, "response")
    command = CommandV1.model_validate(_response("stock_count_mismatch", "recount_tonight", "Dock will recount both bins tonight."))
    assert command.op == "model_request_response" and command.request == "stock_count_mismatch"
    decisions = model_decisions([command.model_dump(mode="python")])
    _known(content, decisions)
    assert decisions == [{"request_response": {"request": "stock_count_mismatch", "choice": "recount_tonight", "note": "Dock will recount both bins tonight."}}]
    section = new_section(content, ["plain", "response"])
    section.teams[1] = response
    records = run_round(section, 1, [[], decisions])
    r_plain, r_response = records
    assert response.spend_lines["inbox stock_count_mismatch"] == pytest.approx(0.02)
    assert response.spend == pytest.approx(plain.spend + 0.02)
    assert response.err["item"] < plain.err["item"]
    assert r_response["K12_inv_acc"] > r_plain["K12_inv_acc"]
    assert r_response["why"]["K12_inv_acc"]["response_delta"] == pytest.approx(0.006)
    assert r_response["request_responses"] == [{
        "request": "stock_count_mismatch", "title": "Stock count mismatch on the dock",
        "level": "operational", "level_label": "Operational", "system_role": "TPS",
        "persona": "tom_becker", "persona_name": "Tom Becker", "persona_role": "Outbound Logistics Manager",
        "choice": "recount_tonight", "choice_label": "Recount the two bins tonight",
        "choice_detail": "Assign the dock team to recount both bins before the next shift and correct the stock record.",
        "effect_text": "Costs $0.02M in overtime; cuts item data error by 1.5 points and improves inventory accuracy.",
        "cost_text": "$0.02M", "note": "Dock will recount both bins tonight.", "round": 1,
    }]
    assert response.request_responses["stock_count_mismatch"]["note"] == "Dock will recount both bins tonight."
    # Notes are non-scoring narration: differing notes cannot change any numeric outcome.
    with_note = new_team(content, "a")
    with_other_note = new_team(content, "b")
    section2 = new_section(content, ["a", "b"])
    section2.teams = [with_note, with_other_note]
    cut = {"request_response": {"request": "stock_count_mismatch", "choice": "hold_shipment", "note": "one note"}}
    cut2 = {"request_response": {"request": "stock_count_mismatch", "choice": "hold_shipment", "note": "a completely different note"}}
    records2 = run_round(section2, 1, [[cut], [cut2]])
    for key in ("firm_score", "K12_inv_acc", "K8_on_time", "K16_close_days", "forecast_q", "revenue", "op_margin"):
        assert records2[0][key] == pytest.approx(records2[1][key])
    assert records2[0]["request_responses"][0]["note"] == "one note"
    assert records2[1]["request_responses"][0]["note"] == "a completely different note"
    # The debrief payload carries the response.
    view = _view(content, response, history=[(1, r_response)], round_number=2)
    assert view["history"][0]["request_responses"][0]["choice_label"] == "Recount the two bins tonight"
    assert view["history"][0]["request_responses"][0]["level"] == "operational"


def test_response_validation_refuses_future_duplicate_unknown_and_long_notes():
    content = _content()
    team = new_team(content, "t")
    # Future request (round 2) cannot be answered in round 1.
    with pytest.raises(DecisionError, match="has not arrived yet"):
        apply_decisions(content, team, 1, [{"request_response": {"request": "margin_variance_report", "choice": "reconcile_margin"}}])
    # Unknown choice and unknown request are refused before application.
    with pytest.raises(DecisionError, match="offered responses"):
        _known(content, [{"request_response": {"request": "stock_count_mismatch", "choice": "made_up"}}])
    with pytest.raises(DecisionError, match="not in this case's Inbox"):
        _known(content, [{"request_response": {"request": "made_up", "choice": "recount_tonight"}}])
    # Duplicate responses in one round are refused.
    duplicate = [
        {"request_response": {"request": "stock_count_mismatch", "choice": "recount_tonight"}},
        {"request_response": {"request": "stock_count_mismatch", "choice": "log_only"}},
    ]
    with pytest.raises(DecisionError, match="only one response"):
        _known(content, duplicate)
    with pytest.raises(DecisionError, match="only one response"):
        apply_decisions(content, team, 1, duplicate)
    # A long note is refused.
    long_note = "x" * (content["inbox"]["note_max"] + 1)
    with pytest.raises(DecisionError, match="optional note"):
        _known(content, [{"request_response": {"request": "stock_count_mismatch", "choice": "recount_tonight", "note": long_note}}])
    with pytest.raises(DecisionError, match="optional note"):
        apply_decisions(content, team, 1, [{"request_response": {"request": "stock_count_mismatch", "choice": "recount_tonight", "note": long_note}}])
    # Once answered, a request cannot be answered again in a later round.
    apply_decisions(content, team, 1, [{"request_response": {"request": "stock_count_mismatch", "choice": "log_only"}}])
    with pytest.raises(DecisionError, match="already answered"):
        apply_decisions(content, team, 2, [{"request_response": {"request": "stock_count_mismatch", "choice": "recount_tonight"}}])
    # An unaffordable response is refused by the budget check (spend a near-full budget first).
    broke = new_team(content, "broke")
    broke.budget_left = -content["budget_per_round"] - 1.0
    with pytest.raises(DecisionError, match="over budget"):
        apply_decisions(content, broke, 1, [{"request_response": {"request": "stock_count_mismatch", "choice": "hold_shipment"}}])


def test_ten_round_game_can_answer_every_level_and_records_responses_in_debrief():
    content = _content()
    section = new_section(content, ["full"])
    team = section.teams[0]
    chosen = {
        1: ("stock_count_mismatch", "recount_tonight"),
        2: ("margin_variance_report", "reconcile_margin"),
        3: ("portfolio_risk_review", "risk_register"),
        4: ("shift_training_records", "supervisor_check"),
        5: ("vendor_support_date", "plan_migration"),
        6: ("auditor_evidence_trail", "targeted_controls"),
        7: ("customer_delivery_dates", "manual_call"),
        8: ("forecast_seasonal_peak", "clean_history"),
        9: ("growth_or_resilience", "committee_review"),
        10: ("quality_incident", "sampling_check"),
    }
    records = []
    for t in range(1, 11):
        request_key, choice = chosen[t]
        record = run_round(section, t, [[{"request_response": {"request": request_key, "choice": choice}}]])[0]
        records.append((t, record))
        assert record["request_responses"][0]["request"] == request_key
        assert team.request_responses[request_key]["round"] == t
    levels = {row["level"] for _, record in records for row in record["request_responses"]}
    assert levels == {"operational", "tactical", "strategic"}
    history_view = _view(content, team, history=records, round_number=11)
    history = history_view["history"]
    assert len(history) == 10
    assert all(len(row["request_responses"]) == 1 for row in history)
    assert {row["request_responses"][0]["level"] for row in history} == {"operational", "tactical", "strategic"}
    assert team.request_responses["quality_incident"]["choice"] == "sampling_check"
    assert all(team.err[entity] <= content["data"]["error_ceiling"] for entity in team.err)
    # Round state serialization keeps answers and response effects for resume.
    restored = team_from_json(team_to_json(team))
    assert restored.request_responses == team.request_responses
    assert restored.response_effects == team.response_effects


def test_grounded_persona_reply_is_deterministic_state_scoped_and_non_scoring():
    content = _content()
    team = new_team(content, "t")
    section = new_section(content, ["t"])
    section.teams = [team]
    rec = run_round(section, 1, [[]])[0]
    view = _view(content, team, history=[(1, rec)], round_number=2)
    before = team_to_json(team)
    reply = inbox.deterministic_reply(content, team, 2, view["inbox"], "tom_becker")
    assert "Tom Becker" in reply and "Outbound Logistics Manager" in reply
    assert "operational level" in reply.lower() or "Operational level" in reply
    assert "Pick lists must match the pallet" in reply
    assert "round 2" in reply.lower() and "open Inbox request" in reply
    assert "Last closed round firm score" in reply
    assert "highest open data error" in reply
    assert "makes no recommendation and does not change the score" in reply
    assert team_to_json(team) == before
    assert inbox.deterministic_reply(content, team, 2, view["inbox"], "tom_becker") == reply
    # Every roster persona has a usable authored reply.
    for key in content["inbox"]["personas"]:
        text = inbox.deterministic_reply(content, team, 2, view["inbox"], key)
        assert content["inbox"]["personas"][key]["name"] in text
        assert "does not change the score" in text
    # Grounding facts come from real state.
    facts = inbox.grounding_facts(content, team, 2, view["inbox"])
    as_dict = {key: display for key, display, _num, _unit in facts}
    assert as_dict["round"] == "Round 2"
    assert as_dict["open_inbox_requests"] == str(view["inbox"]["open_count"])
    assert as_dict["capital_available"].startswith("$")
    assert as_dict["firm_score"].endswith("%")


def test_service_saves_and_closes_request_response_command(tmp_path):
    pack = load_runtime_pack(PACK_080)
    engine = _base_engine(tmp_path / "inbox.db")
    TransformationRoundV1.__table__.create(engine)
    service = SimulationService(engine, pack)
    service.initialize(1, 1, "cost_leadership")

    def patch(commands):
        return SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})

    view = service.patch_sheet(1, 1, 1, 0, patch([_response("stock_count_mismatch", "recount_tonight", "saved note")]))
    assert view.revision == 1
    locked = service.lock(1, 1, 1, view.revision).locked_revision
    service.advance(1, 1, 1, locked)
    with Session(engine) as session:
        row = session.get(TransformationRoundV1, (1, 1))
        state = row.state["teams"]["1"]
        record = row.results["1"]["record"]
        assert state["request_responses"]["stock_count_mismatch"]["choice"] == "recount_tonight"
        assert state["request_responses"]["stock_count_mismatch"]["note"] == "saved note"
        assert record["request_responses"][0]["request"] == "stock_count_mismatch"
        assert record["why"]["K12_inv_acc"]["response_delta"] == pytest.approx(0.006)
    engine.dispose()
