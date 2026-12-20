"""Shared helpers for the pilot section: calibrated AI rivals and command conversion."""

from __future__ import annotations

# Ampfield Energy is the human M2-301 team in the pilot. The other companies are AI
# rivals following calibrated archetype scripts, so their results remain comparable to
# the reviewed calibration bands (rather than repeating invalid purchases every round).
AI_PROFILES: dict[str, str] = {
    "Cellmark Power": "median",
    "Northstar Cell Works": "competent",
    "Kestrel Batteries": "median",
    "Helio Storage": "negligent",
    "Brimstone Cells": "negligent",
}


def ai_profile(team_name: str) -> str:
    return AI_PROFILES.get(team_name, "median")


def commands_from_decisions(decisions: list[dict]) -> list[dict]:
    """Convert calibrated script_decisions output into persisted transformation commands."""
    out: list[dict] = []
    for index, decision in enumerate(decisions):
        if "buy" in decision:
            out.append({
                "key": f"buy_{decision['buy']}", "op": "model_buy", "option": decision["buy"],
                "rollout": decision["rollout"], "train": float(decision["train"]),
                "licences": float(decision["licences"]), "cutover": decision["cutover"],
            })
        elif "hire" in decision:
            out.append({
                "key": f"hire_{decision['hire']}_{index}", "op": "model_hire",
                "kind": decision["hire"], "units": int(decision.get("n", 1)),
            })
        elif any(key in decision for key in ("audit", "cleanse", "govern")):
            action = next(key for key in ("audit", "cleanse", "govern") if key in decision)
            out.append({
                "key": f"{action}_{decision[action]}", "op": "model_data",
                "action": action, "entity": decision[action],
            })
        else:
            raise ValueError(f"unsupported script decision: {decision}")
    return out
