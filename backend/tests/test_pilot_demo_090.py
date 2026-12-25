"""Pilot/demo round helper: 0.9 competitive scripts convert to valid sheet commands."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND / "scripts"))

from app.simulation.content import load_runtime_pack  # noqa: E402
from app.simulation.types import CommandV1  # noqa: E402
from app.transformation.competition_calibrate import script_decisions  # noqa: E402
from app.transformation.runtime import model_decisions  # noqa: E402
from pilot_common import ai_profile, commands_from_decisions  # noqa: E402


def test_all_090_rival_script_decisions_convert_to_valid_commands():
    pack = load_runtime_pack(BACKEND / "packs" / "quellis_transformation_090")
    content = pack.transformation
    converted = 0
    for script in content["scripts"]:
        for round_number in range(1, int(content["rounds"]) + 1):
            decisions = script_decisions(content, script, round_number)
            commands = commands_from_decisions(decisions, round_number)
            for command in commands:
                CommandV1.model_validate(command)
                converted += 1
            model_decisions(commands)  # every command maps back to a runtime model decision
    assert converted > 0


def test_090_profiles_use_authored_script_names():
    assert ai_profile("Northstar Cell Works", "0.9.0") == "competent_cost_leadership"
    assert ai_profile("Cellmark Power", "0.9.0") == "median"
    assert ai_profile("Helio Storage", "0.9.0") == "negligent"
    assert ai_profile("Northstar Cell Works", "0.8.0") == "competent"


def test_legacy_080_decisions_still_convert():
    decisions = [
        {"cleanse": "item"},
        {"buy": "hybrid_plat", "rollout": "basic", "train": 0.6, "licences": 1.0, "cutover": "bigbang"},
        {"hire": "developer", "n": 2},
    ]
    commands = commands_from_decisions(decisions, 1)
    assert [command["op"] for command in commands] == ["model_data", "model_buy", "model_hire"]
    for command in commands:
        CommandV1.model_validate(command)
