"""Laudon chapter 1: IS strategic objectives, hard gates and derived advantage.

Pack 0.8.0 adds four selectable IS strategic objectives (up to three chosen), a displayed
survival baseline, hard gates on specialized options, a bounded alignment multiplier and
a derived (never selectable) competitive advantage diagnostic. Packs without an
``objectives`` block keep the exact 0.7.0 behaviour: every helper here returns neutral
values when the block is absent or no objectives are selected.
"""

from __future__ import annotations

import copy
from typing import Any, Iterable


class ObjectiveError(ValueError):
    """An objectives choice the pack rules refuse. Nothing is applied."""


def _block(content: dict[str, Any]) -> dict[str, Any] | None:
    block = content.get("objectives")
    return block if isinstance(block, dict) else None


def rules(content: dict[str, Any]) -> dict[str, Any]:
    return dict((_block(content) or {}).get("rules") or {})


def selectable(content: dict[str, Any]) -> list[dict[str, Any]]:
    return list((_block(content) or {}).get("selectable") or [])


def selectable_keys(content: dict[str, Any]) -> list[str]:
    return [str(row["key"]) for row in selectable(content)]


def label_for(content: dict[str, Any], key: str) -> str:
    for row in selectable(content):
        if row.get("key") == key:
            return str(row.get("label") or key)
    return str(key).replace("_", " ").title()


def option_gate(content: dict[str, Any], option_key: str) -> dict[str, Any] | None:
    option = (content.get("options") or {}).get(option_key) or {}
    gate = option.get("objective_gate")
    return gate if isinstance(gate, dict) and gate else None


def gate_ok(gate: dict[str, Any] | None, selected: Iterable[str]) -> bool:
    if not gate:
        return True
    have = set(selected or [])
    all_of = list(gate.get("all_of") or [])
    any_of = list(gate.get("any_of") or [])
    if all_of and not set(all_of) <= have:
        return False
    if any_of and not (set(any_of) & have):
        return False
    return True


def gate_why(content: dict[str, Any], gate: dict[str, Any] | None) -> str:
    if not gate:
        return ""
    all_of = list(gate.get("all_of") or [])
    any_of = list(gate.get("any_of") or [])
    parts: list[str] = []
    if all_of:
        labels = [label_for(content, key) for key in all_of]
        if len(labels) == 1:
            parts.append(f"Requires IS objective: {labels[0]}")
        else:
            parts.append("Requires IS objectives: " + ", ".join(labels[:-1]) + f" and {labels[-1]}")
    if any_of:
        labels = [label_for(content, key) for key in any_of]
        if len(labels) == 1:
            parts.append(f"Requires IS objective: {labels[0]}")
        else:
            parts.append("Requires one of these IS objectives: " + ", ".join(labels[:-1]) + f" or {labels[-1]}")
    return "; ".join(parts)


def validate_selection(content: dict[str, Any], selected: Any) -> list[str]:
    block = _block(content)
    if block is None:
        raise ObjectiveError("this case does not use IS strategic objectives")
    if not isinstance(selected, list):
        raise ObjectiveError("IS objectives must be a list")
    keys = selectable_keys(content)
    if not keys:
        raise ObjectiveError("this case has no selectable IS objectives")
    r = rules(content)
    minimum = int(r.get("min_selected", 1))
    maximum = int(r.get("max_selected", 3))
    chosen = list(selected)
    if len(chosen) < min(1, minimum) or not chosen:
        raise ObjectiveError(f"choose between {max(1, minimum)} and {maximum} IS objectives")
    if len(chosen) > maximum:
        raise ObjectiveError(f"choose no more than {maximum} IS objectives")
    if len(set(chosen)) != len(chosen):
        raise ObjectiveError("IS objectives cannot repeat")
    unknown = [key for key in chosen if key not in keys]
    if unknown:
        raise ObjectiveError("one of the IS objectives is not in this case")
    return chosen


def pending_selection(content: dict[str, Any], commands: Iterable[dict[str, Any]]) -> list[str] | None:
    """The saved objective choice in the current sheet, when valid."""
    found: list[str] | None = None
    count = 0
    for command in commands or []:
        if command.get("op") != "model_objectives":
            continue
        count += 1
        try:
            found = validate_selection(content, list(command.get("objectives") or []))
        except ObjectiveError:
            found = None
    return found if count == 1 else None


def apply_selection(content: dict[str, Any], team: Any, round_number: int, selected: Any) -> float:
    """Apply a sheet's objective choice to a team; return the change charge in $M.

    Free selection and changes run through the end of the free round. One paid change is
    allowed in the following change window, with alignment settling for the configured
    disruption rounds. After the lock round, a different choice is refused (an unchanged
    choice is a harmless no-op).
    """
    block = _block(content)
    if block is None:
        raise ObjectiveError("this case does not use IS strategic objectives")
    chosen = validate_selection(content, selected)
    prior = list(getattr(team, "objectives", []) or [])
    if chosen == prior:
        return 0.0
    r = rules(content)
    free_until = int(r.get("free_until_round", 2))
    change_until = int(r.get("change_until_round", 5))
    lock_round = int(r.get("lock_round", 6))
    cost = 0.0
    if round_number > free_until:
        if round_number >= lock_round or round_number > change_until:
            raise ObjectiveError(f"IS objectives are locked from round {lock_round}")
        if int(getattr(team, "objective_changes", 0) or 0) >= 1:
            raise ObjectiveError("only one IS objective change is allowed after round 2")
        cost = float(r.get("change_cost", 0.0))
        team.objective_changes = int(getattr(team, "objective_changes", 0) or 0) + 1
        team.objective_disruption_until = round_number + max(1, int(r.get("disruption_rounds", 2))) - 1
    team.objectives = chosen
    return cost


def alignment_multiplier(content: dict[str, Any], team: Any, option_key: str, round_number: int) -> float:
    """Bounded objective-alignment multiplier for one option's capability values."""
    if _block(content) is None:
        return 1.0
    selected = list(getattr(team, "objectives", []) or [])
    if not selected:
        return 1.0
    if round_number <= int(getattr(team, "objective_disruption_until", 0) or 0):
        return 1.0
    option = (content.get("options") or {}).get(option_key) or {}
    fit = option.get("objective_fit") or {}
    if not isinstance(fit, dict) or not fit:
        return 1.0
    score = sum(float(fit.get(key, 0.0) or 0.0) for key in selected)
    if score <= 0:
        return 1.0
    r = rules(content)
    cap = max(0.0, float(r.get("alignment_cap", 0.0)))
    bonus = max(0.0, float(r.get("alignment_bonus", 0.0)))
    return 1.0 + bonus * min(cap, score)


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _percentile(values: list[float], index: int) -> float:
    n = len(values)
    if n <= 1:
        return 0.5
    lower = sum(1 for value in values if value < values[index])
    equal = sum(1 for value in values if value == values[index]) - 1
    return _clamp01((lower + 0.5 * equal) / (n - 1))


def _pct(value: float) -> str:
    return f"{float(value) * 100:.1f}%"


def assign_competitive_advantage(content: dict[str, Any], records: list[dict[str, Any]]) -> list[dict[str, Any] | None]:
    """Derive leader / contender / follower from relative section performance.

    With peers, each component is a peer percentile rank (ties share the middle rank) and
    the score is their mean. A solo section uses normalized firm score, share against the
    opening share, and margin against the pack's target. This diagnostic never changes a
    score, a gate or a BSC weight.
    """
    block = _block(content)
    if block is None:
        return [None for _ in records]
    config = block.get("competitive_advantage") or {}
    r = rules(content)
    leader_at = float(r.get("leader_at", 0.67))
    contender_at = float(r.get("contender_at", 0.33))
    labels = config.get("levels") or {}
    basis = "peers" if len(records) > 1 else "solo"
    basis_text = str((config.get("summary_text") or {}).get(basis) or "")
    question = str(config.get("question") or "")
    raw = [
        (float(record.get("firm_score", 0.0) or 0.0),
         float(record.get("K5_share", 0.0) or 0.0),
         float(record.get("op_margin", 0.0) or 0.0))
        for record in records
    ]
    slots = float((content.get("market") or {}).get("incumbent_slots", 0.0))
    opening_share = 1.0 / (1.0 + slots)
    margin_target = float(r.get("solo_margin_target", 0.15))
    out: list[dict[str, Any] | None] = []
    for index, record in enumerate(records):
        firm, share, margin = raw[index]
        if basis == "peers":
            columns = [
                ("firm_score", "Firm score", firm, [row[0] for row in raw]),
                ("market_share", "Market share", share, [row[1] for row in raw]),
                ("operating_margin", "Operating margin", margin, [row[2] for row in raw]),
            ]
            components = []
            measures = []
            for key, label, value, values in columns:
                rank = _percentile(values, index)
                measures.append(rank)
                components.append({
                    "key": key, "label": label, "value": value, "value_text": _pct(value),
                    "measure": round(rank, 4), "measure_text": f"{rank * 100:.0f}% peer percentile",
                })
        else:
            firm_norm = _clamp01(firm)
            share_norm = _clamp01(share / (2.0 * opening_share)) if opening_share > 0 else 0.0
            margin_norm = _clamp01(margin / margin_target) if margin_target > 0 else 0.0
            measures = [firm_norm, share_norm, margin_norm]
            components = [
                {"key": "firm_score", "label": "Firm score", "value": firm, "value_text": _pct(firm),
                 "measure": round(firm_norm, 4), "measure_text": f"{firm_norm * 100:.0f}% of full marks"},
                {"key": "market_share", "label": "Market share vs opening",
                 "value": share, "value_text": _pct(share), "measure": round(share_norm, 4),
                 "measure_text": f"{share_norm * 100:.0f}% of twice the opening share"},
                {"key": "operating_margin", "label": "Operating margin vs target",
                 "value": margin, "value_text": _pct(margin), "measure": round(margin_norm, 4),
                 "measure_text": f"{margin_norm * 100:.0f}% of the operating-margin target"},
            ]
        score = _clamp01(sum(measures) / len(measures))
        if score >= leader_at:
            level = "leader"
        elif score >= contender_at:
            level = "contender"
        else:
            level = "follower"
        out.append({
            "key": level,
            "label": str(labels.get(level) or level.title()),
            "score": round(score, 4),
            "score_text": f"{score * 100:.0f}%",
            "basis": basis,
            "basis_text": basis_text,
            "question": question,
            "components": components,
        })
    return out


def build_view(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    history: list[tuple[int, dict[str, Any]]],
    pending: list[str] | None = None,
) -> dict[str, Any] | None:
    """The student-facing objectives payload; None for packs without the layer."""
    block = _block(content)
    if block is None:
        return None
    catalog_rows = selectable(content)
    assets: dict[str, list[str]] = {str(row["key"]): [] for row in catalog_rows}
    for option_key, option in (content.get("options") or {}).items():
        gate = option.get("objective_gate")
        if not isinstance(gate, dict):
            continue
        for key in list(gate.get("all_of") or []) + list(gate.get("any_of") or []):
            if key in assets:
                name = str(option.get("name") or option_key)
                if name not in assets[key]:
                    assets[key].append(name)
    catalog = [
        {
            "key": row["key"],
            "label": row["label"],
            "textbook": row.get("textbook") or row["label"],
            "why": row.get("why") or "",
            "focus": row.get("focus") or "",
            "assets": assets.get(row["key"], []),
        }
        for row in catalog_rows
    ]
    selected = list(pending) if pending is not None else list(getattr(team, "objectives", []) or [])
    r = rules(content)
    free_until = int(r.get("free_until_round", 2))
    change_until = int(r.get("change_until_round", 5))
    lock_round = int(r.get("lock_round", 6))
    changes_used = int(getattr(team, "objective_changes", 0) or 0)
    cost = float(r.get("change_cost", 0.0))
    cost_text = f"${round(cost * 1_000_000):,}"
    disruption = max(1, int(r.get("disruption_rounds", 2)))
    if round_number >= lock_round or round_number > change_until:
        can_change = False
        state_text = f"IS objectives are locked from round {lock_round}."
    elif round_number <= free_until:
        can_change = True
        state_text = f"Free to choose or change through round {free_until}."
    elif changes_used >= 1:
        can_change = False
        state_text = "Your one change has been used; objectives are locked for the rest of the game."
    else:
        can_change = True
        state_text = (f"One change is allowed this round: {cost_text}, with {disruption} rounds "
                      f"for alignment to settle.")
    last_round = None
    ca = None
    if history:
        last_round, last_record = history[-1]
        if isinstance(last_record, dict) and isinstance(last_record.get("competitive_advantage"), dict):
            ca = copy.deepcopy(last_record["competitive_advantage"])
            ca["round"] = last_round
    survival = block.get("survival") or {}
    derived = block.get("competitive_advantage") or {}
    return {
        "intro": block.get("intro") or "",
        "catalog": catalog,
        "selected": selected,
        "current": list(getattr(team, "objectives", []) or []),
        "min_selected": int(r.get("min_selected", 1)),
        "max_selected": int(r.get("max_selected", 3)),
        "can_change": bool(can_change),
        "changes_used": changes_used,
        "free_until_round": free_until,
        "change_until_round": change_until,
        "lock_round": lock_round,
        "change_cost_text": cost_text,
        "disruption_rounds": disruption,
        "alignment_bonus": float(r.get("alignment_bonus", 0.0)),
        "alignment_cap": float(r.get("alignment_cap", 0.0)),
        "state_text": state_text,
        "survival": {
            "label": survival.get("label") or "Survival",
            "textbook": survival.get("textbook") or "Survival",
            "summary": survival.get("summary") or "",
            "obligations": list(survival.get("obligations") or []),
        },
        "competitive_advantage": ca,
        "competitive_advantage_info": {
            "label": derived.get("label") or "Competitive Advantage",
            "textbook": derived.get("textbook") or "Competitive advantage",
            "summary": derived.get("summary") or "",
            "question": derived.get("question") or "",
            "no_result_text": derived.get("no_result_text") or "",
        },
    }
