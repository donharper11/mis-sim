"""Shared helpers for pilot/demo sections: calibrated AI rivals and command conversion."""

from __future__ import annotations

# Ampfield Energy is the human M2-301 team in the pilot. The other companies are AI
# rivals following calibrated archetype scripts, so their results remain comparable to
# the reviewed calibration bands (rather than repeating invalid purchases every round).
AI_PROFILES_080: dict[str, str] = {
    "Cellmark Power": "median",
    "Northstar Cell Works": "competent",
    "Kestrel Batteries": "median",
    "Helio Storage": "negligent",
    "Brimstone Cells": "negligent",
}

# 0.9.0 uses the competitive engine's authored script names. The roles mirror the
# calibrated 0.8 pilot: Northstar competent (aligned cost leadership), two median
# rivals, and two negligent rivals.
AI_PROFILES_090: dict[str, str] = {
    "Cellmark Power": "median",
    "Northstar Cell Works": "competent_cost_leadership",
    "Kestrel Batteries": "median",
    "Helio Storage": "negligent",
    "Brimstone Cells": "negligent",
}

# Backwards-compatible 0.8 alias.
AI_PROFILES = AI_PROFILES_080

_LEGACY_ACTIONS = ("audit", "cleanse", "govern")
_BUY_OPTIONAL_ENGINE_FIELDS = {
    "redesign": "rollout_redesign",
    "rights": "rollout_rights",
    "sponsor": "rollout_sponsor",
    "power_users": "rollout_power_users",
    "incentives": "rollout_incentives",
    "project_team": "rollout_project_team",
}
_TRAINING_OPTIONAL_FIELDS = (
    "training_format",
    "training_provider",
    "training_hours",
    "training_practice",
    "training_coach",
)


def ai_profile(team_name: str, pack_version: str = "0.8.0") -> str:
    profiles = AI_PROFILES_090 if pack_version == "0.9.0" else AI_PROFILES_080
    return profiles.get(team_name, "median")


def _key(value: str) -> str:
    return value[:48]


def _buy_command(decision: dict, *, key_prefix: str = "buy_") -> dict:
    """Build a model_buy sheet command from either an engine or legacy buy decision."""
    option = decision.get("option", decision.get("buy"))
    command: dict = {
        "key": _key(f"{key_prefix}{option}"),
        "op": "model_buy",
        "option": option,
        "rollout": decision.get("rollout", "role"),
        "train": float(decision.get("train", 1.0)),
        "licences": float(decision.get("licences", 1.0)),
        "cutover": decision.get("cutover", "bigbang"),
    }
    for source, target in _BUY_OPTIONAL_ENGINE_FIELDS.items():
        if decision.get(source) is not None:
            command[target] = int(decision[source])
    for source, target in _BUY_OPTIONAL_ENGINE_FIELDS.items():
        if decision.get(target) is not None:
            command[target] = int(decision[target])
    if decision.get("addons"):
        command["addons"] = dict(decision["addons"])
    if decision.get("tier"):
        command["tier"] = decision["tier"]
    for field in _TRAINING_OPTIONAL_FIELDS:
        if decision.get(field) is not None:
            command[field] = decision[field]
    return command


def _competition_command(decision: dict, index: int, round_number: int) -> dict:
    """Convert one 0.9 competitive-engine decision into a sheet command."""
    op = decision.get("op")
    if op == "strategy":
        return {
            "key": _key(f"strategy_r{round_number}"), "op": "model_strategy",
            "strategy": decision["strategy"],
        }
    if op == "objectives":
        return {
            "key": _key(f"objectives_r{round_number}"), "op": "model_objectives",
            "objectives": list(decision.get("objectives") or []),
        }
    if op == "buy":
        return _buy_command(decision)
    if op == "data":
        action, entity = decision["action"], decision["entity"]
        return {
            "key": _key(f"{action}_{entity}"), "op": "model_data",
            "action": action, "entity": entity,
        }
    if op == "train_existing":
        target = decision["target"]
        command: dict = {
            "key": _key(f"training_{target}_r{round_number}"), "op": "model_training",
            "target": target, "train": float(decision.get("train", 1.0)),
        }
        for field in _TRAINING_OPTIONAL_FIELDS:
            if decision.get(field) is not None:
                command[field] = decision[field]
        return command
    if op == "program":
        program = decision["program"]
        command = {
            "key": _key(f"program_{program}"), "op": "model_program", "program": program,
        }
        if decision.get("target"):
            command["target"] = decision["target"]
        return command
    if op == "hire":
        kind = decision["kind"]
        return {
            "key": _key(f"hire_{kind}_{index}"), "op": "model_hire",
            "kind": kind, "units": int(decision.get("units", decision.get("n", 1))),
        }
    raise ValueError(f"unsupported competition script decision: {decision}")


def commands_from_decisions(decisions: list[dict], round_number: int = 0) -> list[dict]:
    """Convert script_decisions output into persisted transformation commands.

    Supports both the 0.8 model-decision shapes (``buy``/``hire``/``cleanse``...) and
    the 0.9 competitive-engine op shapes (``op: buy|data|strategy|objectives|...``).
    """
    out: list[dict] = []
    for index, decision in enumerate(decisions):
        if "op" in decision:
            out.append(_competition_command(decision, index, round_number))
            continue
        if "buy" in decision:
            out.append(_buy_command(decision))
        elif "hire" in decision:
            out.append({
                "key": _key(f"hire_{decision['hire']}_{index}"), "op": "model_hire",
                "kind": decision["hire"], "units": int(decision.get("n", 1)),
            })
        elif "strategy" in decision:
            out.append({
                "key": _key(f"strategy_r{round_number}"), "op": "model_strategy",
                "strategy": decision["strategy"],
            })
        elif "objectives" in decision:
            out.append({
                "key": _key(f"objectives_r{round_number}"), "op": "model_objectives",
                "objectives": list(decision.get("objectives") or []),
            })
        elif any(key in decision for key in _LEGACY_ACTIONS):
            action = next(key for key in _LEGACY_ACTIONS if key in decision)
            out.append({
                "key": _key(f"{action}_{decision[action]}"), "op": "model_data",
                "action": action, "entity": decision[action],
            })
        elif "existing_training" in decision:
            target = decision["existing_training"]
            command = {
                "key": _key(f"training_{target}_r{round_number}"), "op": "model_training",
                "target": target, "train": float(decision.get("train", 1.0)),
            }
            for field in _TRAINING_OPTIONAL_FIELDS:
                if decision.get(field) is not None:
                    command[field] = decision[field]
            out.append(command)
        else:
            raise ValueError(f"unsupported script decision: {decision}")
    return out
