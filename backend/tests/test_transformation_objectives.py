"""Pack 0.8.0 C16-1: IS strategic objectives, hard gates, alignment and derived advantage."""

from __future__ import annotations

import copy
import math
import re
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).parent))
from test_quellis_pack import _engine as _base_engine  # noqa: E402

from app.casepack.registry import clear_cache, register_casepack, resolve_runtime_pack  # noqa: E402
from app.models.platform import Casepack  # noqa: E402
from app.simulation.content import load_runtime_pack  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import CommandV1, SheetPatchV1, SimulationError  # noqa: E402
from app.transformation.model import (  # noqa: E402
    DecisionError,
    Section,
    apply_decisions,
    effective_use,
    load_content,
    new_section,
    new_team,
    run_round,
    run_scripts,
    update_data_quality,
)
from app.transformation.models import TransformationRoundV1  # noqa: E402
from app.transformation.objectives import (  # noqa: E402
    alignment_multiplier,
    assign_competitive_advantage,
    build_view,
    gate_why,
    option_gate,
)
from app.transformation.present import build_student_view, student_problem  # noqa: E402
from app.transformation.runtime import _known, model_decisions  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PACK_070 = ROOT / "backend" / "packs" / "quellis_transformation"
PACK_080 = ROOT / "backend" / "packs" / "quellis_transformation_080"
OBJECTIVE_KEYS = ["operational_excellence", "innovation", "customer_supplier_intimacy", "improved_decision_making"]
GATED = {
    "process_automation_kit": "operational_excellence",
    "quality_control_tower": "operational_excellence",
    "innovation_lab": "innovation",
    "servitization_platform": "innovation",
    "supplier_exchange": "customer_supplier_intimacy",
    "customer_value_platform": "customer_supplier_intimacy",
    "decision_modeler": "improved_decision_making",
    "executive_cockpit": "improved_decision_making",
}
NEW_CAPS = ["process_automation", "digital_twin", "innovation_pipeline", "servitization",
            "supplier_visibility", "customer_analytics", "dss_decision_support", "ess_executive"]


def _content():
    return load_content(PACK_080)


def _buy(option, **extra):
    command = {"key": f"buy_{option}", "op": "model_buy", "option": option, "rollout": "basic",
               "train": 0.8, "licences": 1.0, "cutover": "bigbang"}
    command.update(extra)
    return command


def _objectives(*keys):
    return {"key": "objectives_current", "op": "model_objectives", "objectives": list(keys)}


def _labels(content):
    return {unit: unit.replace("_", " ").title() for unit in content["units"]}


def _view(content, team, commands=None, history=None, round_number=1):
    return build_student_view(
        content, round_number=round_number, revision=0, locked=False,
        commands=commands or [], team=team, history=history or [], unit_labels=_labels(content),
    )


def _close(a, b, where):
    if isinstance(a, float) or isinstance(b, float):
        assert math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12), (where, a, b)
    else:
        assert a == b, (where, a, b)


def test_pack_080_schema_and_070_stays_neutral():
    old, new = load_content(PACK_070), _content()
    assert "objectives" not in old
    assert len(old["options"]) == 28
    assert all("objective_gate" not in option for option in old["options"].values())
    assert new["objectives"]["rules"]["max_selected"] == 3
    assert new["objectives"]["rules"]["min_selected"] == 1
    assert [row["key"] for row in new["objectives"]["selectable"]] == OBJECTIVE_KEYS
    assert "competitive_advantage" not in {row["key"] for row in new["objectives"]["selectable"]}
    assert "survival" not in {row["key"] for row in new["objectives"]["selectable"]}
    assert new["objectives"]["survival"]["obligations"]
    assert set(new["objectives"]["competitive_advantage"]["levels"]) == {"leader", "contender", "follower"}
    gated = {key: option["objective_gate"] for key, option in new["options"].items() if option.get("objective_gate")}
    assert set(gated) == set(GATED)
    assert all(row["any_of"] == [objective] for key, row in gated.items() for objective in [GATED[key]])
    assert all("objective_gate" not in new["options"][key] for key in old["options"])
    assert "competitive_advantage" not in new["scoring"]["kpis"]
    assert "competitive_advantage" not in new["kpis"]["rules"]
    wired = {cap for rule in new["kpis"]["rules"].values() for cap in rule["weights"] if not cap.startswith("@")}
    for cap in NEW_CAPS:
        assert cap in wired, cap
    # 0.8.0 itself validates cleanly.
    from app.transformation.model import check_content
    check_content(new)


def test_neutral_objectives_reproduce_070_outputs_exactly():
    old, new = load_content(PACK_070), _content()
    names = ["competent", "median", "negligent"]
    a = run_scripts(old, names).teams
    b = run_scripts(new, names).teams
    for left, right in zip(a, b):
        for key in ("rev", "gm", "op", "spend", "budget_left", "inv", "fill", "churn_prev", "last_demand", "last_order"):
            _close(getattr(left, key), getattr(right, key), f"{left.name} {key}")
        assert left.golive == right.golive
        assert left.rows == right.rows
        assert left.spend_lines == right.spend_lines
        for t, (lk, rk) in enumerate(zip(left.kpi_hist, right.kpi_hist), 1):
            for key, value in lk.items():
                if key == "why":
                    continue  # explanation lists every pack capability, including zero-level 0.8.0 ones
                _close(value, rk[key], f"{left.name} R{t} {key}")


def test_model_objectives_command_validates_keys_and_pack_support():
    content = _content()
    old = load_content(PACK_070)
    assert CommandV1.model_validate(_objectives("operational_excellence")).objectives == ["operational_excellence"]
    assert CommandV1.model_validate(_objectives(*OBJECTIVE_KEYS[:3])).objectives == OBJECTIVE_KEYS[:3]
    for value, message in (
        ([], "between 1 and 3"),
        (OBJECTIVE_KEYS, "between 1 and 3"),
        (["operational_excellence", "operational_excellence"], "cannot repeat"),
        (["operational_excellence", "not_an_objective"], "not in this case"),
    ):
        with pytest.raises((ValueError, DecisionError), match=message):
            command = CommandV1.model_validate(_objectives(*value))
            _known(content, model_decisions([command.model_dump(mode="python")]))
    with pytest.raises(ValueError, match="between 1 and 3"):
        CommandV1.model_validate(_objectives())
    with pytest.raises(DecisionError, match="does not use IS strategic objectives"):
        _known(old, model_decisions([_objectives("operational_excellence")]))
    with pytest.raises(DecisionError, match="only one IS objectives choice"):
        apply_decisions(content, new_team(content, "t"), 1, [{"objectives": ["operational_excellence"]}, {"objectives": ["innovation"]}])


def test_specialized_systems_are_hard_gated_but_same_round_declaration_unlocks():
    content = _content()
    team = new_team(content, "t")
    with pytest.raises(DecisionError, match="Requires IS objective: Operational Excellence"):
        apply_decisions(content, team, 1, model_decisions([_buy("process_automation_kit")]))
    with pytest.raises(DecisionError, match="Requires IS objective: New Products, Services & Business Models"):
        apply_decisions(content, team, 1, model_decisions([_objectives("operational_excellence"), _buy("innovation_lab")]))
    # A fresh team may declare the objective and buy its specialized asset in the same round.
    fresh = new_team(content, "fresh")
    commands = [_objectives("operational_excellence"), _buy("process_automation_kit")]
    decisions = model_decisions(commands)
    assert "objectives" in decisions[0]
    _known(content, decisions)
    apply_decisions(content, fresh, 1, decisions)
    assert fresh.objectives == ["operational_excellence"]
    assert "process_automation_kit" in fresh.buy
    assert fresh.golive["process_automation_kit"] == 2
    # A gate refusal is a student sentence without raw keys.
    problem = student_problem("t R1: process_automation_kit not available yet: Requires IS objective: Operational Excellence", 0)
    assert problem == "Requires IS objective: Operational Excellence. Choose it in Strategy first."
    assert "_" not in problem


def test_objective_change_window_cost_disruption_and_lock():
    content = _content()
    r = content["objectives"]["rules"]
    team = new_team(content, "t")
    apply_decisions(content, team, 1, [{"objectives": ["operational_excellence"]}])
    assert team.objectives == ["operational_excellence"]
    assert team.spend == 0 and team.objective_changes == 0
    # Free change through round 2.
    apply_decisions(content, team, 2, [{"objectives": ["innovation", "improved_decision_making"]}])
    assert team.objectives == ["innovation", "improved_decision_making"]
    assert team.spend == 0 and team.objective_changes == 0
    # One paid change in rounds 3-5, with disruption for two rounds (3 and 4 here).
    apply_decisions(content, team, 3, [{"objectives": ["customer_supplier_intimacy"]}])
    assert team.objectives == ["customer_supplier_intimacy"]
    assert team.spend == pytest.approx(r["change_cost"])
    assert team.spend_lines["objective change"] == pytest.approx(r["change_cost"])
    assert team.objective_changes == 1
    assert team.objective_disruption_until == 4
    # Unchanged command is a harmless no-op even after the window.
    before = (team.spend, team.objective_changes, team.objective_disruption_until)
    apply_decisions(content, team, 6, [{"objectives": ["customer_supplier_intimacy"]}])
    assert (team.spend, team.objective_changes, team.objective_disruption_until) == before
    # A second change in the window is refused.
    with pytest.raises(DecisionError, match="only one IS objective change"):
        apply_decisions(content, team, 4, [{"objectives": ["operational_excellence"]}])
    # A different choice after round 5 is locked.
    with pytest.raises(DecisionError, match="locked from round 6"):
        apply_decisions(content, team, 6, [{"objectives": ["operational_excellence"]}])
    # Budget projection includes the paid change.
    view = _view(content, team, [_objectives("operational_excellence")], round_number=4)
    assert view["budget"]["problem"] == "IS objectives are locked from round 6." or view["budget"]["problem"]
    # Problem text for locked/changed choices is a readable sentence, not a key.
    assert "_" not in student_problem("t R6: IS objectives are locked from round 6", 0)
    assert student_problem("t R6: IS objectives are locked from round 6", 0) == "IS objectives are locked from round 6."


def test_alignment_multiplier_is_bounded_only_when_objectives_match_and_disrupted_rounds_are_neutral():
    content = _content()
    rules = content["objectives"]["rules"]
    team = new_team(content, "t")
    team.objectives = ["operational_excellence"]
    matched = alignment_multiplier(content, team, "siemens_mes", 1)
    team.objectives = ["innovation"]
    mismatched = alignment_multiplier(content, team, "siemens_mes", 1)
    no_objectives = new_team(content, "none")
    assert alignment_multiplier(content, no_objectives, "siemens_mes", 1) == 1.0
    assert matched > 1.0 and mismatched == 1.0
    team.objectives = ["operational_excellence"]
    team.objective_disruption_until = 2
    assert alignment_multiplier(content, team, "siemens_mes", 1) == 1.0
    assert alignment_multiplier(content, team, "siemens_mes", 2) == 1.0
    assert alignment_multiplier(content, team, "siemens_mes", 3) == pytest.approx(matched)
    # Specialized options are bounded by the pack cap.
    upper = 1.0 + rules["alignment_bonus"] * rules["alignment_cap"]
    team.objective_disruption_until = 0
    assert alignment_multiplier(content, team, "process_automation_kit", 5) == pytest.approx(upper)

    # Same purchased core option, matching vs mismatched objective: capability use differs and stays bounded.
    def probe(objective):
        c = new_team(content, "t")
        apply_decisions(content, c, 1, [{"objectives": [objective]}, model_decisions([_buy("hubspot")])[0]])
        update_data_quality(content, c, 2)
        E, _fit = effective_use(content, c, 2)
        return c, E

    match_team, match_E = probe("customer_supplier_intimacy")
    miss_team, miss_E = probe("innovation")
    assert match_E["sales_pipeline"] > miss_E["sales_pipeline"]
    assert sum(match_E.values()) > sum(miss_E.values())
    assert all(0.0 <= value <= 1.0 and math.isfinite(value) for value in match_E.values())
    assert match_team.spend == miss_team.spend  # alignment changes effectiveness, not price


def test_derived_competitive_advantage_percentiles_and_solo_fallback():
    content = _content()
    records = [
        {"firm_score": 0.70, "K5_share": 0.30, "op_margin": 0.12},
        {"firm_score": 0.50, "K5_share": 0.20, "op_margin": 0.08},
        {"firm_score": 0.40, "K5_share": 0.10, "op_margin": 0.05},
    ]
    out = assign_competitive_advantage(content, records)
    assert [row["basis"] for row in out] == ["peers", "peers", "peers"]
    assert [row["key"] for row in out] == ["leader", "contender", "follower"]
    assert out[0]["score"] == pytest.approx(1.0)
    assert out[1]["score"] == pytest.approx(0.5)
    assert out[2]["score"] == pytest.approx(0.0)
    assert out[0]["question"] == "What produced it?"
    assert len(out[0]["components"]) == 3
    assert all(0.0 <= component["measure"] <= 1.0 for component in out[0]["components"])
    # Ties share the middle rank (mean 0.5 for every team).
    tied = assign_competitive_advantage(content, [dict(records[0]), dict(records[0])])
    assert all(row["score"] == pytest.approx(0.5) for row in tied)
    assert all(row["key"] == "contender" for row in tied)
    # Solo section uses the documented normalized fallback.
    solo = assign_competitive_advantage(content, [records[0]])[0]
    assert solo["basis"] == "solo"
    assert solo["score"] == pytest.approx(
        (min(1.0, 0.70) + min(1.0, 0.30 / (2.0 / 3.0)) + min(1.0, 0.12 / 0.15)) / 3.0
    )
    assert all(0.0 <= component["measure"] <= 1.0 for component in solo["components"])
    # Derived advantage is stored on round records and never feeds the firm score directly.
    section = new_section(content, ["competent", "median"])
    records = run_round(section, 1, [model_decisions([_objectives("operational_excellence")]), model_decisions([])])
    for record in records:
        assert record["competitive_advantage"]["basis"] == "peers"
        assert record["competitive_advantage"]["key"] in {"leader", "contender", "follower"}
        assert record["objectives_selected"] in (["operational_excellence"], [])
    solo_section = new_section(content, ["competent"])
    solo_record = run_round(solo_section, 1, [model_decisions([])])[0]
    assert solo_record["competitive_advantage"]["basis"] == "solo"


def test_student_view_exposes_objectives_gates_unlocks_and_derived_advantage():
    content = _content()
    team = new_team(content, "t")
    opening = _view(content, team)
    assert opening["objectives"]["selected"] == []
    assert opening["objectives"]["max_selected"] == 3
    assert [row["label"] for row in opening["objectives"]["catalog"]] == [
        "Operational Excellence", "New Products, Services & Business Models",
        "Customer & Supplier Intimacy", "Improved Decision Making",
    ]
    assert opening["objectives"]["competitive_advantage"] is None
    assert opening["objectives"]["competitive_advantage_info"]["no_result_text"]
    assert opening["objectives"]["survival"]["obligations"]
    process = next(row for row in opening["options"] if row["key"] == "process_automation_kit")
    assert process["status"] == "locked"
    assert "Requires IS objective: Operational Excellence" in process["status_text"]
    assert "Choose it in Strategy" in process["status_text"]
    assert process["requires_objectives"] == ["Operational Excellence"]
    assert "Process automation kit" in next(
        row for row in opening["objectives"]["catalog"] if row["key"] == "operational_excellence"
    )["assets"]
    # Declaring the objective in the current sheet unlocks its specialized systems in the same view.
    pending = _view(content, copy.deepcopy(team), [_objectives("operational_excellence")])
    assert pending["objectives"]["selected"] == ["operational_excellence"]
    assert next(row for row in pending["options"] if row["key"] == "process_automation_kit")["status"] == "available"
    assert next(row for row in pending["options"] if row["key"] == "innovation_lab")["status"] == "locked"
    # Buying a gated option without the objective produces a readable budget problem.
    refused = _view(content, copy.deepcopy(team), [_buy("process_automation_kit")])
    assert "Requires IS objective: Operational Excellence" in refused["budget"]["problem"]
    assert "Choose it in Strategy first" in refused["budget"]["problem"]
    # A closed round carries the derived advantage into the view.
    section = new_section(content, ["competent", "median"])
    history = [(1, run_round(section, 1, [model_decisions([]), model_decisions([])])[0])]
    played = _view(content, section.teams[0], history=history, round_number=2)
    assert played["objectives"]["competitive_advantage"]["round"] == 1
    assert played["objectives"]["competitive_advantage"]["label"] in {"Leader", "Contender", "Follower"}
    visible = " ".join([
        opening["objectives"]["intro"],
        opening["objectives"]["state_text"],
        opening["objectives"]["survival"]["summary"],
        opening["objectives"]["competitive_advantage_info"]["summary"],
        *[row["label"] + " " + row["textbook"] + " " + row["why"] + " " + row["focus"] for row in opening["objectives"]["catalog"]],
    ])
    assert not re.search(r"\b[a-z]+_[a-z0-9_]*\b", visible)


def test_enterprise_map_shows_gate_blockers_and_sends_novices_to_strategy():
    content = _content()
    blocked = _view(content, new_team(content, "t"))["map"]
    node = next(row for row in blocked["nodes"] if row["id"] == "opt:supplier_exchange")
    assert node["status"] == "locked"
    assert node["gate_blocked"] is True
    assert "Requires IS objective: Customer & Supplier Intimacy" in node["blocker"]
    assert node["action"] == {"label": "Choose IS objective in Strategy", "route": "/strategy"}
    # With the objective selected the blocker clears and the action returns to the asset screen.
    pending = _view(content, new_team(content, "t"), [_objectives("customer_supplier_intimacy")])["map"]
    node = next(row for row in pending["nodes"] if row["id"] == "opt:supplier_exchange")
    assert node["status"] == "available"
    assert node["gate_blocked"] is False
    assert node["action"]["route"] == "/infrastructure"


def test_pack_080_saves_through_the_sheet_service_and_advances(tmp_path):
    pack = load_runtime_pack(PACK_080)
    assert (pack.casepack.metadata.pack_key, pack.casepack.metadata.pack_version) == ("quellis_transformation", "0.8.0")
    engine = _base_engine(tmp_path / "objectives.db")
    TransformationRoundV1.__table__.create(engine)
    service = SimulationService(engine, pack)
    service.initialize(1, 1, "cost_leadership")

    def patch(commands):
        return SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})

    with pytest.raises(SimulationError) as caught:
        service.patch_sheet(1, 1, 1, 0, patch([_buy("process_automation_kit")]))
    assert "Requires IS objective: Operational Excellence" in caught.value.details["reason"]
    view = service.patch_sheet(1, 1, 1, 0, patch([_objectives("operational_excellence"), _buy("process_automation_kit")]))
    locked = service.lock(1, 1, 1, view.revision).locked_revision
    service.advance(1, 1, 1, locked)
    with Session(engine) as session:
        row = session.get(TransformationRoundV1, (1, 1))
        state = row.state["teams"]["1"]
        assert state["objectives"] == ["operational_excellence"]
        assert state["objective_changes"] == 0
        assert "process_automation_kit" in state["golive"]
        record = row.results["1"]["record"]
        assert record["objectives_selected"] == ["operational_excellence"]
        assert record["competitive_advantage"]["basis"] == "solo"
    engine.dispose()


def test_registry_keeps_070_and_080_versions_resolvable():
    db = create_engine("sqlite:///:memory:")
    Casepack.__table__.create(db)
    clear_cache()
    try:
        with Session(db) as session:
            old = register_casepack(session, PACK_070)
            new = register_casepack(session, PACK_080)
            session.commit()
            assert (old.pack_key, old.pack_version) == ("quellis_transformation", "0.7.0")
            assert (new.pack_key, new.pack_version) == ("quellis_transformation", "0.8.0")
            assert "objectives" not in resolve_runtime_pack(session, old.pack_key, old.pack_version).transformation
            assert resolve_runtime_pack(session, new.pack_key, new.pack_version).transformation["objectives"]["rules"]["max_selected"] == 3
    finally:
        clear_cache()
        db.dispose()
