"""Pack 0.7.0: explicit asset classes, shared-enterprise options and existing-system training."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.simulation.types import CommandV1
from app.transformation.model import (
    DecisionError,
    Section,
    apply_decisions,
    load_content,
    new_team,
    run_round,
)
from app.transformation.runtime import _known, model_decisions

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "backend" / "packs" / "quellis_transformation"


def _content():
    return load_content(PACK)


def test_new_options_have_explicit_asset_classes_and_categories():
    content = _content()
    options = content["options"]
    assert options["collab"]["asset_class"] == "infrastructure"
    assert options["collab"]["category"] == "Collaboration"
    assert options["knowledge"]["asset_class"] == "infrastructure"
    assert options["knowledge"]["category"] == "Knowledge"
    assert options["data_mart"]["asset_class"] == "application"
    assert options["data_mart"]["category"] == "Data mart"
    assert options["cloud"]["asset_class"] == "infrastructure"
    assert options["sap"]["asset_class"] == "application"
    assert options["warehouse"]["asset_class"] == "infrastructure"
    assert options["bi_olap"]["asset_class"] == "application"
    assert set(content["display"]["asset_classes"]) == {"infrastructure", "application"}
    assert content["decision_fields"]["training"]["existing_per_user"] > 0


def test_model_training_command_maps_and_validates():
    content = _content()
    command = CommandV1(
        key="training_email", op="model_training", target="email", train=0.6,
        training_format="vendor", training_provider="integrator",
        training_hours=20, training_practice=60, training_coach=30,
    ).model_dump(mode="python")
    decisions = model_decisions([command])
    assert decisions[0]["existing_training"] == "email"
    assert decisions[0]["train"] == 0.6
    assert decisions[0]["training_format"] == "vendor"
    _known(content, decisions)
    with pytest.raises(DecisionError, match="not an existing system"):
        _known(content, [{"existing_training": "not_a_system", "train": 0.5}])


def test_existing_system_training_improves_training_coverage_and_costs_money():
    content = _content()
    untrained = new_team(content, "untrained")
    trained = new_team(content, "trained")
    section = Section(content=content, teams=[untrained, trained])
    decision = {
        "existing_training": "email", "train": 0.6,
        "training_format": "class", "training_provider": "hr",
        "training_hours": 12, "training_practice": 40, "training_coach": 20,
    }
    run_round(section, 1, [[], [decision]])
    assert trained.kpi_hist[0]["K19_trained"] == pytest.approx(0.6)
    assert untrained.kpi_hist[0]["K19_trained"] == 0.0
    assert any(line.startswith("training existing email") for line in trained.spend_lines)
    assert trained.spend > untrained.spend


def test_existing_training_requires_prior_owned_option_or_inherited_asset():
    content = _content()
    team = new_team(content, "t")
    with pytest.raises(DecisionError, match="not an existing system to train"):
        apply_decisions(content, team, 1, [{"existing_training": "hubspot", "train": 0.5}])


def test_new_shared_infrastructure_options_affect_turnover_when_live():
    content = _content()
    plain = new_team(content, "plain")
    equipped = new_team(content, "equipped")
    section = Section(content=content, teams=[plain, equipped])
    buys = [
        {"buy": "collab", "rollout": "basic", "train": 0.8, "licences": 1.0, "cutover": "bigbang"},
        {"buy": "knowledge", "rollout": "basic", "train": 0.8, "licences": 1.0, "cutover": "bigbang"},
    ]
    run_round(section, 1, [[], buys])
    run_round(section, 2, [[], []])
    assert equipped.E["enterprise_collaboration"] > 0
    assert equipped.E["knowledge_mgmt"] > 0
    assert equipped.kpi_hist[1]["K20_turnover"] < plain.kpi_hist[1]["K20_turnover"]


def test_data_mart_requires_a_live_data_store():
    content = _content()
    team = new_team(content, "t")
    buy = {"buy": "data_mart", "rollout": "basic", "train": 0.8, "licences": 1.0, "cutover": "bigbang"}
    with pytest.raises(DecisionError, match="not available yet"):
        apply_decisions(content, team, 1, [buy])
    section = Section(content=content, teams=[team])
    run_round(section, 1, [[{"buy": "warehouse", "rollout": "basic", "train": 0.8, "licences": 1.0, "cutover": "bigbang"}]])
    run_round(section, 2, [[buy]])
    assert "data_mart" in team.buy
