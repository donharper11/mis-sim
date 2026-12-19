"""Pack 0.8.0 C16-2: Chapter 6 governance policy, recurring audit, file-silo diagnostics
and the NoSQL/Hadoop/data-mining options."""

from __future__ import annotations

import copy
import math
import re
import sys
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).parent))
from test_quellis_pack import _engine as _base_engine  # noqa: E402

from app.simulation.content import load_runtime_pack  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import CommandV1, SheetPatchV1, SimulationError  # noqa: E402
from app.transformation.governance import (  # noqa: E402
    GovernanceError,
    block as governance_block,
    cleanse_factor,
    defaults as governance_defaults,
    drift_multiplier,
    file_silo_diagnostics,
    policy_cost,
    policy_for_team,
    run_audit,
    validate_policy,
)
from app.transformation.model import (  # noqa: E402
    DecisionError,
    apply_decisions,
    check_content,
    effective_use,
    load_content,
    new_section,
    new_team,
    run_round,
    run_scripts,
    unlock_ok,
    update_data_quality,
)
from app.transformation.models import TransformationRoundV1  # noqa: E402
from app.transformation.present import build_student_view, student_problem  # noqa: E402
from app.transformation.runtime import _known, model_decisions  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PACK_070 = ROOT / "backend" / "packs" / "quellis_transformation"
PACK_080 = ROOT / "backend" / "packs" / "quellis_transformation_080"
GOVERNANCE_FIELDS = ["ownership", "access", "quality_gate", "retention", "audit_cadence"]
NEW_OPTIONS = {"nosql_store", "hadoop_platform", "data_mining_workbench"}
NEW_CAPS = ["nosql_store", "big_data_processing", "data_mining"]


def _content():
    return load_content(PACK_080)


def _labels(content):
    return {unit: unit.replace("_", " ").title() for unit in content["units"]}


def _view(content, team, commands=None, history=None, round_number=1):
    return build_student_view(
        content, round_number=round_number, revision=0, locked=False,
        commands=commands or [], team=team, history=history or [], unit_labels=_labels(content),
    )


def _policy(ownership="none", access="open", quality_gate="none", retention="none", audit_cadence="none"):
    return {
        "key": "governance_current", "op": "model_governance",
        "ownership": ownership, "access": access, "quality_gate": quality_gate,
        "retention": retention, "audit_cadence": audit_cadence,
    }


def _buy(option, **extra):
    command = {"key": f"buy_{option}", "op": "model_buy", "option": option, "rollout": "basic",
               "train": 0.8, "licences": 1.0, "cutover": "bigbang"}
    command.update(extra)
    return command


def _apply_policy(content, team, round_number, policy):
    apply_decisions(content, team, round_number, [{"governance": {key: policy[key] for key in GOVERNANCE_FIELDS}}])


def _close(a, b, where):
    if isinstance(a, float) or isinstance(b, float):
        assert math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12), (where, a, b)
    else:
        assert a == b, (where, a, b)


def test_pack_080_governance_and_data_options_schema_and_070_is_untouched():
    old, new = load_content(PACK_070), _content()
    assert "governance" not in old
    assert len(old["options"]) == 28
    assert not (NEW_OPTIONS & set(old["options"]))
    block = new["governance"]
    assert list(block["fields"]) == GOVERNANCE_FIELDS
    assert block["defaults"] == {key: ("none" if key not in {"access"} else "open") for key in GOVERNANCE_FIELDS}
    assert block["fields"]["quality_gate"]["options"]["master_match"]["requires"] == ["mdm"]
    assert block["fields"]["audit_cadence"]["options"]["sample"]["sample_entities"] == ["vendor", "customer", "production"]
    assert block["fields"]["audit_cadence"]["options"]["full"]["coverage"] == "all"
    assert set(block["audit"]["remediation"]) == set(new["data"]["entities"])
    assert set(block["file_silo"]["items"]) == {
        "data_redundancy", "program_data_dependence", "inflexibility", "poor_security", "no_sharing",
    }
    options = new["options"]
    assert NEW_OPTIONS <= set(options)
    assert options["nosql_store"]["asset_class"] == "infrastructure"
    assert options["hadoop_platform"]["asset_class"] == "infrastructure"
    assert options["data_mining_workbench"]["asset_class"] == "application"
    assert options["nosql_store"]["need"] == 7 and options["nosql_store"]["caps"] == {"nosql_store": 0.85}
    assert options["hadoop_platform"]["caps"] == {"big_data_processing": 0.80}
    assert options["data_mining_workbench"]["caps"] == {"data_mining": 0.75, "demand_forecasting": 0.30}
    assert "objective_gate" not in options["nosql_store"]
    assert "data_mining_workbench" in new["unlocks"] and "hadoop_platform" in new["unlocks"]
    assert "nosql_store" not in new["unlocks"]
    wired = {cap for rule in new["kpis"]["rules"].values() for cap in rule["weights"] if not cap.startswith("@")}
    for cap in NEW_CAPS:
        assert cap in wired, cap
    check_content(new)
    # A broken governance block is refused.
    broken = copy.deepcopy(new)
    broken["governance"]["fields"].pop("retention")
    with pytest.raises(ValueError, match="governance.fields"):
        check_content(broken)
    broken = copy.deepcopy(new)
    broken["governance"]["audit"]["remediation"].pop("vendor")
    with pytest.raises(ValueError, match="remediation"):
        check_content(broken)


def test_neutral_governance_keeps_exact_070_outputs_and_no_cost():
    old, new = load_content(PACK_070), _content()
    names = ["competent", "median", "negligent"]
    a, b = run_scripts(old, names).teams, run_scripts(new, names).teams
    for left, right in zip(a, b):
        for key in ("rev", "gm", "op", "spend", "budget_left", "inv", "fill", "churn_prev", "last_demand", "last_order"):
            _close(getattr(left, key), getattr(right, key), f"{left.name} {key}")
        assert left.golive == right.golive
        assert left.rows == right.rows
        assert left.spend_lines == right.spend_lines
        assert right.governance == {}
        assert right.audit_history == []
        for t, (lk, rk) in enumerate(zip(left.kpi_hist, right.kpi_hist), 1):
            for key, value in lk.items():
                if key == "why":
                    continue
                _close(value, rk[key], f"{left.name} R{t} {key}")
    assert all("audit_report" not in record for team in b for record in team.kpi_hist)


def test_governance_command_validates_and_only_pack_080_accepts_it():
    content, old = _content(), load_content(PACK_070)
    command = CommandV1.model_validate(_policy("assigned", "role_based", "validation", "statutory", "sample"))
    assert command.ownership == "assigned" and command.audit_cadence == "sample"
    decisions = model_decisions([command.model_dump(mode="python")])
    assert decisions[0]["governance"]["audit_cadence"] == "sample"
    _known(content, decisions)
    with pytest.raises(DecisionError, match="does not use a data-governance policy"):
        _known(old, decisions)
    for patch in (
        {"ownership": "everyone"},
        {"access": "secret"},
        {"quality_gate": "perfect"},
        {"retention": "forever"},
        {"audit_cadence": "sometimes"},
    ):
        raw = _policy()
        raw.update(patch)
        with pytest.raises(ValueError):
            CommandV1.model_validate(raw)
    incomplete = _policy()
    incomplete.pop("retention")
    with pytest.raises(ValueError, match="requires retention"):
        CommandV1.model_validate(incomplete)
    with pytest.raises(DecisionError, match="only one governance policy"):
        apply_decisions(content, new_team(content, "t"), 1, [
            {"governance": validate_policy(content, {key: _policy()[key] for key in GOVERNANCE_FIELDS})},
            {"governance": validate_policy(content, {key: _policy("assigned")[key] for key in GOVERNANCE_FIELDS})},
        ])
    with pytest.raises(GovernanceError, match="does not use a data-governance policy"):
        validate_policy(old, {key: _policy()[key] for key in GOVERNANCE_FIELDS})


def test_policy_cost_drift_cleanse_and_master_match_prerequisite():
    content = _content()
    prices = content["governance"]["fields"]
    costs = {
        "ownership": prices["ownership"]["options"]["assigned"]["cost"],
        "access": prices["access"]["options"]["role_based"]["cost"],
        "quality_gate": prices["quality_gate"]["options"]["validation"]["cost"],
        "retention": prices["retention"]["options"]["statutory"]["cost"],
        "audit_cadence": prices["audit_cadence"]["options"]["full"]["cost"],
    }
    team = new_team(content, "t")
    policy = _policy("assigned", "role_based", "validation", "statutory", "full")
    apply_decisions(content, team, 1, model_decisions([policy]))
    expected_cost = sum(costs.values())
    assert team.governance == {key: policy[key] for key in GOVERNANCE_FIELDS}
    assert team.spend == pytest.approx(expected_cost)
    assert team.spend_lines["governance"] == pytest.approx(expected_cost)
    assert team.budget_left == pytest.approx(content["budget_per_round"] - expected_cost)
    # No new command still charges the standing policy each round.
    apply_decisions(content, team, 2, [])
    assert team.spend == pytest.approx(2 * expected_cost)
    # Neutral policy costs nothing.
    neutral = new_team(content, "n")
    apply_decisions(content, neutral, 1, [])
    assert neutral.spend == 0 and neutral.spend_lines == {}
    assert policy_cost(content, validate_policy(content, {key: _policy()[key] for key in GOVERNANCE_FIELDS})) == 0

    # Drift multiplier and ownership cleansing effect are pack-driven and deterministic.
    selected = validate_policy(content, {key: policy[key] for key in GOVERNANCE_FIELDS})
    neutral_policy = validate_policy(content, {key: _policy()[key] for key in GOVERNANCE_FIELDS})
    assert drift_multiplier(content, neutral_policy) == 1.0
    assert drift_multiplier(content, selected) == pytest.approx(0.75 * 0.90 * 0.50 * 0.95)
    assert cleanse_factor(content, neutral_policy, content["data"]["cleanse_factor"]) == pytest.approx(0.60)
    assert cleanse_factor(content, selected, content["data"]["cleanse_factor"]) == pytest.approx(0.55)
    plain, governed = new_team(content, "plain"), new_team(content, "governed")
    governed.governance = dict(selected)
    for entity in plain.err:
        plain.err[entity] = 0.12
        governed.err[entity] = 0.12
    update_data_quality(content, plain, 2)
    update_data_quality(content, governed, 2)
    assert governed.err["vendor"] < plain.err["vendor"]

    # Master-data matching requires MDM live, not merely ordered in the same round.
    gate = new_team(content, "gate")
    with pytest.raises(DecisionError, match="Master-data matching needs Master data management live"):
        apply_decisions(content, gate, 1, model_decisions([_policy(quality_gate="master_match")]))
    problem = student_problem("gate R1: Master-data matching needs Master data management live", 0)
    assert problem == "Master-data matching needs Master data management live."
    gate.golive["mdm"] = 2
    gate.buy["mdm"] = {"buy": "mdm", "rollout": "basic", "train": 0.8, "licences": 0.0, "cutover": "bigbang"}
    with pytest.raises(DecisionError, match="needs Master data management live"):
        apply_decisions(content, gate, 1, model_decisions([_policy(quality_gate="master_match")]))
    apply_decisions(content, gate, 2, model_decisions([_policy(quality_gate="master_match")]))
    assert gate.governance["quality_gate"] == "master_match"


def test_recurring_audit_sample_and_full_are_deterministic_and_persisted():
    content = _content()
    # No cadence -> no report.
    none_team = new_team(content, "none")
    section = new_section(content, ["none"])
    none_record = run_round(section, 1, [model_decisions([_policy()])])[0]
    assert "audit_report" not in none_record
    assert none_team.audit_history == []

    # Full audit reports all six entities from true model error values.
    full_section = new_section(content, ["full"])
    full_team = full_section.teams[0]
    record = run_round(full_section, 1, [model_decisions([_policy(audit_cadence="full")])])[0]
    report = record["audit_report"]
    assert report["round"] == 1 and report["cadence"] == "full" and report["coverage"] == "all"
    assert report["confidence"] == 1.0 and report["checked_count"] == 6
    assert [entry["key"] for entry in report["entities"]] == list(content["data"]["entities"])
    assert all(entry["checked"] for entry in report["entities"])
    for entry in report["entities"]:
        assert entry["error_rate"] == pytest.approx(full_team.err[entry["key"]])
        assert entry["error_text"] == f"{full_team.err[entry['key']] * 100:.1f}%"
        assert set(entry["scores"]) == {"completeness", "accuracy", "uniqueness"}
        assert all(0.0 <= value <= 1.0 for value in entry["scores"].values())
        assert entry["change_text"] == "First audit"
        if entry["issue"]:
            assert entry["issues_text"] and entry["remediation"]
    assert report["issues_count"] == sum(1 for entry in report["entities"] if entry["issue"])
    assert len(full_team.audit_history) == 1
    # Deterministic on a second identical run.
    again = run_round(new_section(content, ["full"]), 1, [model_decisions([_policy(audit_cadence="full")])])[0]
    assert again["audit_report"] == report

    # Sample audit checks exactly the pack's three sample areas and states its confidence.
    sample_section = new_section(content, ["sample"])
    sample_team = sample_section.teams[0]
    sample = run_round(sample_section, 1, [model_decisions([_policy(audit_cadence="sample")])])[0]["audit_report"]
    assert sample["coverage"] == "sample" and sample["confidence"] == 0.8
    checked = [entry["key"] for entry in sample["entities"] if entry["checked"]]
    unchecked = [entry["key"] for entry in sample["entities"] if not entry["checked"]]
    assert checked == ["vendor", "customer", "production"]
    assert unchecked == ["item", "bom", "employee"]
    assert "Sample audit: 3 of 6 data areas checked at 80% confidence" in sample["sample_note"]

    # A second audit compares the checked entities with the prior round.
    sample_team.cleansing.add("vendor")
    sample_team.cleansing.add("customer")
    sample_team.cleansing.add("production")
    second = run_round(sample_section, 2, [model_decisions([_policy(audit_cadence="sample")])])[0]["audit_report"]
    assert second["comparison_round"] == 1
    checked_second = [entry for entry in second["entities"] if entry["checked"]]
    assert all("vs round 1" in entry["change_text"] for entry in checked_second)
    assert any(entry["change_text"].startswith("Improved") for entry in checked_second)
    assert len(sample_team.audit_history) == 2
    visible = " ".join([
        report["label"], report["sample_note"], report["summary"],
        *[entry["name"] + " " + entry["status_text"] + " " + entry["issues_text"] + " " + entry["remediation"] + " " + entry["change_text"]
          for entry in report["entities"]],
    ])
    assert not re.search(r"\b[a-z]+_[a-z0-9_]*\b", visible)


def test_file_silo_diagnostics_follow_real_estate_and_policy():
    content = _content()
    team = new_team(content, "t")
    base = file_silo_diagnostics(content, team, 1, governance_defaults(content))
    assert [row["key"] for row in base] == [
        "data_redundancy", "program_data_dependence", "inflexibility", "poor_security", "no_sharing",
    ]
    assert all(row["status"] in {"open", "reducing", "resolved"} for row in base)
    assert next(row for row in base if row["key"] == "poor_security")["status"] == "open"
    assert "10.7%" in next(row for row in base if row["key"] == "data_redundancy")["evidence"]
    # Planning modern services moves problems to improving with real service names.
    team.golive["integration"] = 2
    team.golive["nosql_store"] = 2
    planned = file_silo_diagnostics(content, team, 1, governance_defaults(content))
    assert next(row for row in planned if row["key"] == "program_data_dependence")["status"] == "reducing"
    assert "NoSQL document and sensor store" in next(
        row for row in planned if row["key"] == "program_data_dependence"
    )["evidence"]
    # Live integration + MDM + a store plus low errors and strong access resolves the problems.
    team.golive["mdm"] = 2
    team.golive["warehouse"] = 2
    team.buy["integration"] = {"addons": {"security": 60}}
    for entity in team.err:
        team.err[entity] = 0.02
    policy = validate_policy(content, {
        "ownership": "assigned", "access": "least_privilege", "quality_gate": "validation",
        "retention": "statutory", "audit_cadence": "full",
    })
    resolved = {row["key"]: row for row in file_silo_diagnostics(content, team, 2, policy)}
    assert resolved["data_redundancy"]["status"] == "resolved"
    assert resolved["program_data_dependence"]["status"] == "resolved"
    assert resolved["inflexibility"]["status"] == "resolved"
    assert resolved["poor_security"]["status"] == "resolved"
    assert resolved["no_sharing"]["status"] == "resolved"
    visible = " ".join(row["label"] + " " + row["status_text"] + " " + row["evidence"] + " " + row["fix"] for row in resolved.values())
    assert not re.search(r"\b[a-z]+_[a-z0-9_]*\b", visible)


def test_student_view_exposes_governance_form_audit_report_and_data_options():
    content = _content()
    team = new_team(content, "t")
    opening = _view(content, team)
    gov = opening["governance"]
    assert [field["key"] for field in gov["fields"]] == GOVERNANCE_FIELDS
    assert gov["selected"] == gov["defaults"] == {
        "ownership": "none", "access": "open", "quality_gate": "none", "retention": "none", "audit_cadence": "none",
    }
    assert gov["cost_per_round_text"] == "No additional cost"
    assert gov["audit_report"] is None and gov["no_report_text"]
    assert len(gov["file_silo"]) == 5
    assert [field["key"] for field in gov["fields"]] == GOVERNANCE_FIELDS
    master = next(field for field in gov["fields"] if field["key"] == "quality_gate")
    master_option = next(option for option in master["options"] if option["key"] == "master_match")
    assert master_option["available"] is False and "Master data management" in master_option["requires_text"]
    options = {row["key"]: row for row in opening["options"]}
    assert options["nosql_store"]["status"] == "available"
    assert options["hadoop_platform"]["status"] == "locked"
    assert "data lake or NoSQL store" in options["hadoop_platform"]["status_text"]
    assert options["data_mining_workbench"]["status"] == "locked"
    assert "item/customer error" in options["data_mining_workbench"]["status_text"]
    # A saved pending policy shows as selected, and the projected budget includes its cost.
    pending = _view(content, copy.deepcopy(team), [_policy("assigned", "role_based", "validation", "statutory", "sample")])
    assert pending["governance"]["selected"]["ownership"] == "assigned"
    assert pending["governance"]["current"]["ownership"] == "none"
    expected = sum(content["governance"]["fields"][field]["options"][value]["cost"] for field, value in {
        "ownership": "assigned", "access": "role_based", "quality_gate": "validation",
        "retention": "statutory", "audit_cadence": "sample",
    }.items())
    assert pending["budget"]["after_decisions"] == round((content["budget_per_round"] - expected) * 1_000_000)
    assert pending["budget"]["problem"] is None
    assert next(row for row in pending["governance"]["file_silo"] if row["key"] == "poor_security")["status"] == "reducing"
    # The prerequisite refusal surfaces as a readable budget problem.
    refused = _view(content, copy.deepcopy(team), [_policy(quality_gate="master_match")])
    assert refused["budget"]["problem"] == "Master-data matching needs Master data management live."
    # A closed round carries its audit report and the selected policy into the view and history.
    section = new_section(content, ["t"])
    commands = model_decisions([_policy("assigned", "open", "validation", "none", "full")])
    record = run_round(section, 1, [commands])[0]
    played = _view(content, section.teams[0], history=[(1, record)], round_number=2)
    assert played["governance"]["audit_report"]["round"] == 1
    assert played["governance"]["selected"]["audit_cadence"] == "full"
    assert played["history"][0]["audit_report"]["checked_count"] == 6
    assert played["history"][0]["governance_policy"]["audit_cadence"] == "full"
    visible = " ".join([
        gov["intro"], gov["no_report_text"], gov["cost_per_round_text"], gov["file_silo_heading"], gov["file_silo_intro"],
        *[field["label"] + " " + field["help"] + " " + field["selected"] for field in gov["fields"]],
        *[option["label"] + " " + option["description"] + " " + option["cost_text"]
          for field in gov["fields"] for option in field["options"]],
        *[row["label"] + " " + row["status_text"] + " " + row["evidence"] + " " + row["fix"] for row in gov["file_silo"]],
    ])
    assert not re.search(r"\b[a-z]+_[a-z0-9_]*\b", visible)


def test_data_options_unlock_use_caps_and_cost_money():
    content = _content()
    team = new_team(content, "t")
    ok, why = unlock_ok(content, "hadoop_platform", team, 1)
    assert not ok and "data lake or NoSQL store" in why
    ok, why = unlock_ok(content, "data_mining_workbench", team, 1)
    assert not ok and "data store" in why
    ok, why = unlock_ok(content, "nosql_store", team, 1)
    assert ok
    # Buy NoSQL; Hadoop unlocks once it is live.
    apply_decisions(content, team, 1, model_decisions([_buy("nosql_store")]))
    assert team.golive["nosql_store"] == 2
    assert not unlock_ok(content, "hadoop_platform", team, 1)[0]
    assert unlock_ok(content, "hadoop_platform", team, 2)[0]
    # Once data foundations and clean source data are live, data-mining workbench unlocks.
    for key in ("warehouse", "integration"):
        team.golive[key] = 2
        team.buy[key] = {"buy": key, "rollout": "basic", "train": 0.8, "licences": 0.0, "cutover": "bigbang"}
    team.err["item"] = 0.04
    team.err["customer"] = 0.04
    assert unlock_ok(content, "data_mining_workbench", team, 2)[0]
    apply_decisions(content, team, 2, model_decisions([_buy("hadoop_platform"), _buy("data_mining_workbench")]))
    assert content["options"]["nosql_store"]["capex"] == 0.16
    assert content["options"]["hadoop_platform"]["capex"] == 0.22
    assert content["options"]["data_mining_workbench"]["capex"] == 0.15
    update_data_quality(content, team, 4)
    E, _fit = effective_use(content, team, 4)
    assert E["nosql_store"] > 0
    assert E["big_data_processing"] > 0
    assert E["data_mining"] > 0
    assert all(0.0 <= value <= 1.0 for value in E.values())


def test_service_saves_governance_advances_and_produces_audit_report(tmp_path):
    pack = load_runtime_pack(PACK_080)
    assert pack.transformation["governance"]["fields"]["ownership"]["label"] == "Data ownership"
    engine = _base_engine(tmp_path / "governance.db")
    TransformationRoundV1.__table__.create(engine)
    service = SimulationService(engine, pack)
    service.initialize(1, 1, "cost_leadership")

    def patch(commands):
        return SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})

    with pytest.raises(SimulationError) as caught:
        service.patch_sheet(1, 1, 1, 0, patch([_policy(quality_gate="master_match", audit_cadence="full")]))
    assert "Master-data matching needs Master data management live" in caught.value.details["reason"]
    commands = [
        _policy("assigned", "role_based", "validation", "statutory", "full"),
        {"key": "cleanse_vendor", "op": "model_data", "action": "cleanse", "entity": "vendor"},
    ]
    view = service.patch_sheet(1, 1, 1, 0, patch(commands))
    locked = service.lock(1, 1, 1, view.revision).locked_revision
    service.advance(1, 1, 1, locked)
    with Session(engine) as session:
        row = session.get(TransformationRoundV1, (1, 1))
        state = row.state["teams"]["1"]
        assert state["governance"] == {
            "ownership": "assigned", "access": "role_based", "quality_gate": "validation",
            "retention": "statutory", "audit_cadence": "full",
        }
        assert len(state["audit_history"]) == 1
        record = row.results["1"]["record"]
        assert record["audit_report"]["round"] == 1
        assert record["audit_report"]["checked_count"] == 6
        assert record["governance_policy"]["access"] == "role_based"
        assert record["audit_report"]["entities"][0]["key"] == "vendor"
        assert record["audit_report"]["entities"][0]["change_text"] == "First audit"
    engine.dispose()
