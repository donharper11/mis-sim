"""P2 S5: the student view uses the pack's words and the engine's figures."""

from __future__ import annotations

import copy
import math
import re
from pathlib import Path

from app.api.words import unit_label
from app.simulation.content import load_runtime_pack
from app.simulation.types import SheetPatchV1
from app.transformation.model import apply_decisions, delivery_lead, load_content, new_section, new_team, run_round, script_decisions
from app.transformation.present import build_student_view, coerce_shares, dollar_text, whole_dollars
from app.transformation.runtime import model_decisions

PACK = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation"
LIVE = PACK.parent / "quellis_energy" / "transformation.yaml"
NEED_NAMES = ["Platform", "ERP", "MES", "Supply chain", "CRM", "HR", "Data", "AI"]


def _pack():
    pack = load_runtime_pack(PACK)
    labels = {unit: unit_label(pack, unit) for unit in pack.transformation["units"]}
    return pack, labels


def _view(content, labels, team, commands, history, round_number, revision=0, locked=False):
    return build_student_view(
        content, round_number=round_number, revision=revision, locked=locked,
        commands=commands, team=team, history=history, unit_labels=labels,
    )


def _buy(option, rollout="none", train=0.0, licences=1.0, cutover="bigbang"):
    return {"key": f"buy_{option}", "op": "model_buy", "option": option, "rollout": rollout,
            "train": train, "licences": licences, "cutover": cutover}


def test_the_catalog_keeps_design_names_and_the_live_pack_has_no_model():
    content = load_content(PACK)
    assert [item["name"] for item in content["display"]["needs"]] == NEED_NAMES
    assert content["scoring"]["needs"] == 8
    assert not LIVE.exists()
    names = {key: option["name"] for key, option in content["options"].items()}
    assert names["sap"] == "SAP S/4HANA Cloud"
    assert names["edi"] == "EDI service"
    assert all("_" not in name and name != key for key, name in names.items())


def test_delivery_lead_is_the_golive_the_engine_stores():
    content = load_content(PACK)
    bare = new_team(content, "1")
    apply_decisions(content, bare, 1, model_decisions([_buy("custom_erp")]))
    promised, actual, missing = delivery_lead(content, "custom_erp", {})
    assert missing == [content["delivery_risk"]["developer_hire"], content["delivery_risk"]["integration_hire"]]
    assert actual == promised + content["delivery_risk"]["slip_rounds"]
    assert bare.promised["custom_erp"] == 1 + promised
    assert bare.golive["custom_erp"] == 1 + actual

    hired = new_team(content, "1")
    commands = [
        {"key": "hire_developer", "op": "model_hire", "kind": "developer", "units": 1},
        {"key": "hire_integration", "op": "model_hire", "kind": "integration", "units": 1},
        _buy("custom_erp"),
    ]
    apply_decisions(content, hired, 1, model_decisions(commands))
    promised, actual, missing = delivery_lead(content, "custom_erp", {"developer": 1, "integration": 1})
    assert missing == [] and actual == promised
    assert hired.golive["custom_erp"] == 1 + actual


def test_a_hire_adds_to_the_people_already_in_the_role():
    content = load_content(PACK)
    team = new_team(content, "1")
    team.hires["developer"] = 1
    apply_decisions(content, team, 1, model_decisions([
        {"key": "hire_developer", "op": "model_hire", "kind": "developer", "units": 2},
    ]))
    assert team.hires["developer"] == 3
    cost = content["hires"]["developer"]["cost"]
    assert math.isclose(team.budget_left, content["budget_per_round"] - 3 * cost)


def test_the_student_budget_matches_the_engine_and_hides_the_error_rate():
    pack, labels = _pack()
    content = pack.transformation
    commands = [
        _buy("edi", rollout="basic", train=0.8, licences=1.0, cutover="phased"),
        {"key": "hire_developer", "op": "model_hire", "kind": "developer", "units": 1},
        {"key": "data_audit_vendor", "op": "model_data", "action": "audit", "entity": "vendor"},
    ]
    opening = new_team(content, "4")
    view = _view(content, labels, copy.deepcopy(opening), commands, [], 1)
    trial = copy.deepcopy(opening)
    apply_decisions(content, trial, 1, model_decisions(commands))
    assert view["budget"]["problem"] is None
    assert view["budget"]["after_decisions"] == whole_dollars(trial.budget_left)
    assert view["budget"]["after_decisions_text"] == dollar_text(view["budget"]["after_decisions"])
    assert view["budget"]["available"] == whole_dollars(content["budget_per_round"])
    assert next(row for row in view["hires"] if row["key"] == "developer")["count"] == 0
    vendor = next(row for row in view["data"] if row["entity"] == "vendor")
    assert vendor["error_text"] is None
    assert vendor["symptom"] == content["display"]["entities"]["vendor"]["symptom"]
    basic = next(row for row in view["rollouts"] if row["key"] == "basic")
    assert basic["label"] == content["rollout"]["basic"]["name"]
    assert basic["training_text"].startswith(dollar_text(whole_dollars(content["rollout"]["basic"]["training_per_user"])))
    phased = next(row for row in view["cutovers"] if row["key"] == "phased")
    assert f"{content['cutover']['phased']['capex_multiplier']:g}" in phased["capital_text"]
    audit = view["data_actions"]["audit"]["effect"]
    assert dollar_text(whole_dollars(content["data"]["audit_cost"])) in audit
    removed = f"{round((1 - content['data']['cleanse_factor']) * 100)}%"
    assert removed in view["data_actions"]["cleanse"]["effect"]
    locked = next(row for row in view["options"] if row["key"] == "bi_olap")
    assert locked["status"] == "locked"
    assert locked["status_text"] == content["unlocks"]["bi_olap"]["why"]
    bare = _view(content, labels, new_team(content, "1"), [], [], 1)
    slipped = next(row for row in bare["options"] if row["key"] == "custom_erp")
    assert slipped["slip_text"] == (
        f"This slips by {content['delivery_risk']['slip_rounds']} round unless the team has "
        f"{content['hires']['developer']['name']} and {content['hires']['integration']['name']}."
    )
    covered = _view(content, labels, copy.deepcopy(opening), commands, [], 1)
    covered_slip = next(row for row in covered["options"] if row["key"] == "custom_erp")["slip_text"]
    assert content["hires"]["developer"]["name"] not in covered_slip
    assert content["hires"]["integration"]["name"] in covered_slip
    visible = []
    for row in view["options"]:
        visible.extend([
            row["label"], row["need_name"], row["kind_label"], row["risk_label"], row["status_text"],
            row["capex_text"], row["opex_text"], row["lead_text"], row["fit_text"], row.get("slip_text") or "",
            *row["units"], *(cap["label"] for cap in row["capabilities"]),
        ])
    assert not re.search(r"\b[a-z]+_[a-z0-9_]*\b", " ".join(visible))


def test_an_unaffordable_plan_names_the_dollar_shortfall():
    pack, labels = _pack()
    content = pack.transformation
    commands = [_buy(key) for key in ("sap", "hybrid_erp", "custom_erp")]
    opening = new_team(content, "7")
    view = _view(content, labels, copy.deepcopy(opening), commands, [], 1)
    trial = copy.deepcopy(opening)
    try:
        apply_decisions(content, trial, 1, model_decisions(commands))
    except Exception:
        pass
    short = whole_dollars(-trial.budget_left)
    assert short > 0
    assert view["budget"]["problem"] == f"These decisions cost {dollar_text(short)} more than the transformation budget."
    assert "7" not in view["budget"]["problem"] or "7" in dollar_text(short)


def test_a_played_round_formats_revenue_cost_and_the_firm_score_from_the_record():
    pack, labels = _pack()
    content = pack.transformation
    section = new_section(content, ["competent"])
    record = run_round(section, 1, [script_decisions(content, "competent", 1)])[0]
    view = _view(content, labels, section.teams[0], [], [(1, record)], 2)
    history = view["history"][0]
    revenue = next(item for item in history["market"] if item["name"] == "Revenue")
    assert revenue["text"] == dollar_text(whole_dollars(record["revenue"]))
    margin = next(item for item in history["market"] if item["name"] == "Operating margin")
    assert margin["text"] == f"{record['op_margin'] * 100:.1f}%"
    demand = next(item for item in history["market"] if item["name"] == "Demand")
    assert demand["text"] == f"{record['demand']:.1f} {content['display']['measures']['demand']['unit']}"
    cost = next(item for item in history["measures"] if item["name"] == "Cost per good kWh")
    assert cost["text"] == f"{record['K3_cost_kwh']:.1f} {content['display']['measures']['K3_cost_kwh']['unit']}"
    assert "000000" not in cost["text"]
    value = next(item for item in history["measures"] if item["name"] == "Net transformation value")
    assert value["text"] == dollar_text(whole_dollars(record["K4_value"]))
    assert history["firm_score"] == f"{record['firm_score'] * 100:.1f}%"
    assert [item["name"] for item in history["perspectives"]] == ["Financial", "Customer", "Internal", "Learning and growth"]
    visible = " ".join(
        [history["firm_score"] or ""]
        + [f"{item['name']} {item['text']}" for item in history["perspectives"] + history["market"] + history["measures"]]
    )
    assert not re.search(r"\bK\d+", visible)
    assert "_" not in visible
    vendor = next(row for row in view["data"] if row["entity"] == "vendor")
    # The competent script audits vendor in round 1, so the next round can show the rate.
    if "vendor" in section.teams[0].audited:
        assert vendor["error_text"] == f"{section.teams[0].err['vendor'] * 100:.1f}%"
        assert vendor["symptom"] is None


def test_a_whole_number_share_still_validates_as_a_command():
    commands = coerce_shares([_buy("edi", rollout="basic", train=1, licences=1, cutover="bigbang")])
    assert type(commands[0]["train"]) is float and commands[0]["train"] == 1.0
    SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})
