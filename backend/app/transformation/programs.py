from __future__ import annotations

import re
from typing import Any

TARGET_KINDS = ("none", "unit", "golive")
EFFECT_KEYS = {
    "capture_bonus", "adoption_bonus", "alignment_bonus", "alignment_objective", "alignment_min_fit",
    "hire_lead_reduction", "risk_slip_mitigation", "kpi_effects", "governance_drift_multiplier",
    "change_capacity_bonus", "trust_bonus",
}
_KEY_RE = re.compile(r"^[a-z][a-z0-9_]*$")


class ProgramError(ValueError):
    """A program decision the rules do not allow. Nothing is applied."""


def block(content: dict[str, Any]) -> dict[str, Any] | None:
    raw = content.get("programs")
    return raw if isinstance(raw, dict) else None


def items(content: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = block(content)
    return (raw or {}).get("items") or {}


def categories(content: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = block(content)
    return (raw or {}).get("categories") or {}


def item(content: dict[str, Any], key: str) -> dict[str, Any] | None:
    return items(content).get(key)


def validate_block(content: dict[str, Any]) -> None:
    raw = block(content)
    if raw is None:
        return
    if not isinstance(raw, dict):
        raise ValueError("programs must be an object")
    for field in ("intro", "note"):
        if not str(raw.get(field) or "").strip():
            raise ValueError(f"programs.{field} is required")
    max_per_round = raw.get("max_per_round")
    if not isinstance(max_per_round, int) or not 1 <= max_per_round <= 4:
        raise ValueError("programs.max_per_round must be an integer between 1 and 4")
    for field in ("repeat_multiplier", "repeat_floor"):
        value = raw.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise ValueError(f"programs.{field} must be between 0 and 1")
    if float(raw["repeat_floor"]) > float(raw["repeat_multiplier"]):
        raise ValueError("programs.repeat_floor cannot exceed repeat_multiplier")
    for field in ("capture_cap", "alignment_cap"):
        value = raw.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 1 <= value <= 2:
            raise ValueError(f"programs.{field} must be between 1 and 2")
    cats = raw.get("categories")
    if not isinstance(cats, dict) or set(cats) != {"organizational", "managerial", "social"}:
        raise ValueError("programs.categories must contain organizational, managerial and social")
    for key, row in cats.items():
        if not isinstance(row, dict) or not str(row.get("label") or "").strip() or not str(row.get("description") or "").strip():
            raise ValueError(f"programs.categories.{key} needs a label and description")
    rows = raw.get("items")
    if not isinstance(rows, dict) or not rows:
        raise ValueError("programs.items must not be empty")
    codes: set[str] = set()
    kpi_rules = set(((content.get("kpis") or {}).get("rules") or {}).keys())
    for key, row in rows.items():
        if not isinstance(key, str) or not _KEY_RE.fullmatch(key):
            raise ValueError(f"program key {key!r} must be lower snake_case")
        code = row.get("code")
        if not isinstance(code, str) or not re.fullmatch(r"PB-\d{2}", code) or code in codes:
            raise ValueError(f"program {key} needs a unique PB-nn code")
        codes.add(code)
        for field in ("name", "table_item", "what", "effect_label", "calendar_title", "calendar_host", "calendar_place"):
            if not str(row.get(field) or "").strip():
                raise ValueError(f"program {key} needs {field}")
        if row.get("complement") not in cats:
            raise ValueError(f"program {key} names an unknown complement")
        if row.get("target_kind") not in TARGET_KINDS:
            raise ValueError(f"program {key} needs a valid target_kind")
        duration = row.get("duration_rounds")
        if not isinstance(duration, int) or not 1 <= duration <= 3:
            raise ValueError(f"program {key} duration_rounds must be between 1 and 3")
        cost = row.get("cost")
        if isinstance(cost, bool) or not isinstance(cost, (int, float)) or not 0 < cost <= 0.5:
            raise ValueError(f"program {key} cost must be between 0 and 0.5")
        involves = row.get("involves")
        if not isinstance(involves, list) or not involves or any(not str(step).strip() for step in involves):
            raise ValueError(f"program {key} needs involves steps")
        effects = row.get("effects")
        if not isinstance(effects, dict) or set(effects) - EFFECT_KEYS:
            raise ValueError(f"program {key} has an unsupported effect")
        for field in ("capture_bonus", "adoption_bonus", "alignment_bonus"):
            value = effects.get(field, 0)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
                raise ValueError(f"program {key} {field} must be between 0 and 1")
        if "alignment_objective" in effects and not _KEY_RE.fullmatch(str(effects["alignment_objective"])):
            raise ValueError(f"program {key} has an invalid alignment objective")
        min_fit = effects.get("alignment_min_fit", 0)
        if isinstance(min_fit, bool) or not isinstance(min_fit, (int, float)) or not 0 <= min_fit <= 1:
            raise ValueError(f"program {key} alignment_min_fit must be between 0 and 1")
        reduction = effects.get("hire_lead_reduction", 0)
        if isinstance(reduction, bool) or not isinstance(reduction, int) or not 0 <= reduction <= 2:
            raise ValueError(f"program {key} hire_lead_reduction must be an integer between 0 and 2")
        if "risk_slip_mitigation" in effects and not isinstance(effects["risk_slip_mitigation"], bool):
            raise ValueError(f"program {key} risk_slip_mitigation must be a boolean")
        drift = effects.get("governance_drift_multiplier", 1)
        if isinstance(drift, bool) or not isinstance(drift, (int, float)) or not 0 < drift <= 1:
            raise ValueError(f"program {key} governance_drift_multiplier must be between 0 and 1")
        for field in ("change_capacity_bonus", "trust_bonus"):
            value = effects.get(field, 0)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
                raise ValueError(f"program {key} {field} must be between 0 and 1")
        kpi_effects = effects.get("kpi_effects") or {}
        if not isinstance(kpi_effects, dict):
            raise ValueError(f"program {key} kpi_effects must be an object")
        for kpi, delta in kpi_effects.items():
            if kpi not in kpi_rules or isinstance(delta, bool) or not isinstance(delta, (int, float)) or not -0.5 <= delta <= 0.5:
                raise ValueError(f"program {key} has an invalid KPI effect for {kpi}")
    if len(rows) < 8 or len(codes) < 8:
        raise ValueError("programs.items must contain at least eight programs")


def prior_count(content: dict[str, Any], team: Any, program_key: str) -> int:
    return sum(1 for entry in (getattr(team, "programs", None) or []) if entry.get("program") == program_key)


def repeat_multiplier(content: dict[str, Any], team: Any, program_key: str) -> float:
    raw = block(content) or {}
    factor = float(raw.get("repeat_multiplier", 0.6))
    floor = float(raw.get("repeat_floor", 0.25))
    return max(floor, factor ** prior_count(content, team, program_key))


def cost_of(content: dict[str, Any], program_key: str) -> float:
    row = item(content, program_key)
    return float((row or {}).get("cost") or 0.0)


def _round_label(round_number: int, duration: int) -> str:
    start = round_number + 1
    end = round_number + duration
    return f"Round {start}" if duration == 1 else f"Rounds {start}–{end}"


def entry_status(content: dict[str, Any], team: Any, entry: dict[str, Any], round_number: int) -> str:
    row = item(content, entry.get("program") or "") or {}
    duration = int(row.get("duration_rounds") or 1)
    bought = int(entry.get("round") or 0)
    if round_number <= bought:
        return "planned"
    if round_number <= bought + duration:
        return "active"
    return "expired"


def active_entries(content: dict[str, Any], team: Any, round_number: int) -> list[dict[str, Any]]:
    out = []
    for entry in getattr(team, "programs", None) or []:
        if entry_status(content, team, entry, round_number) == "active":
            out.append(entry)
    return out


def active_for_round(content: dict[str, Any], team: Any, round_number: int, program_key: str) -> list[dict[str, Any]]:
    return [entry for entry in active_entries(content, team, round_number) if entry.get("program") == program_key]


def _entry_multiplier(entry: dict[str, Any]) -> float:
    try:
        return max(0.0, min(1.0, float(entry.get("effect_multiplier", 1.0))))
    except (TypeError, ValueError):
        return 1.0


def _target_matches(content: dict[str, Any], row: dict[str, Any], entry: dict[str, Any], option_key: str) -> bool:
    kind = row.get("target_kind") or "none"
    target = entry.get("target") or ""
    if kind == "none":
        return True
    if kind == "golive":
        return target == option_key
    if kind == "unit":
        return target in ((content.get("options") or {}).get(option_key) or {}).get("units", [])
    return False


def capture_bonus(content: dict[str, Any], team: Any, round_number: int, option_key: str) -> float:
    total = 0.0
    for entry in active_entries(content, team, round_number):
        row = item(content, entry.get("program") or "") or {}
        effects = row.get("effects") or {}
        bonus = float(effects.get("capture_bonus") or 0.0)
        if bonus and _target_matches(content, row, entry, option_key):
            total += bonus * _entry_multiplier(entry)
    return total


def adoption_bonus(content: dict[str, Any], team: Any, round_number: int, option_key: str) -> float:
    total = 0.0
    for entry in active_entries(content, team, round_number):
        row = item(content, entry.get("program") or "") or {}
        effects = row.get("effects") or {}
        bonus = float(effects.get("adoption_bonus") or 0.0)
        if bonus and _target_matches(content, row, entry, option_key):
            total += bonus * _entry_multiplier(entry)
    return total


def alignment_bonus(content: dict[str, Any], team: Any, round_number: int, option_key: str) -> float:
    option = (content.get("options") or {}).get(option_key) or {}
    fit = option.get("objective_fit") or {}
    total = 0.0
    for entry in active_entries(content, team, round_number):
        row = item(content, entry.get("program") or "") or {}
        effects = row.get("effects") or {}
        bonus = float(effects.get("alignment_bonus") or 0.0)
        objective = effects.get("alignment_objective")
        min_fit = float(effects.get("alignment_min_fit", 0.0) or 0.0)
        if not bonus:
            continue
        score = float(fit.get(objective, 0.0) or 0.0) if objective else 0.0
        if objective is None or (score > 0 and score >= min_fit):
            total += bonus * _entry_multiplier(entry)
    return total


def hire_lead_reduction(content: dict[str, Any], team: Any, round_number: int) -> int:
    reductions = []
    for entry in active_entries(content, team, round_number):
        row = item(content, entry.get("program") or "") or {}
        effects = row.get("effects") or {}
        reduction = int(effects.get("hire_lead_reduction") or 0)
        if reduction > 0:
            reductions.append(reduction)
    return max(reductions) if reductions else 0


def risk_slip_mitigated(content: dict[str, Any], team: Any, round_number: int, option_key: str) -> bool:
    for entry in active_entries(content, team, round_number):
        row = item(content, entry.get("program") or "") or {}
        effects = row.get("effects") or {}
        if effects.get("risk_slip_mitigation") and _target_matches(content, row, entry, option_key):
            return True
    return False


def governance_drift_multiplier(content: dict[str, Any], team: Any, round_number: int) -> float:
    factor = 1.0
    for entry in active_entries(content, team, round_number):
        row = item(content, entry.get("program") or "") or {}
        effects = row.get("effects") or {}
        base = float(effects.get("governance_drift_multiplier", 1.0))
        if base < 1.0:
            factor *= 1.0 - (1.0 - base) * _entry_multiplier(entry)
    return max(0.1, min(1.0, factor))


def kpi_effects(content: dict[str, Any], team: Any, round_number: int) -> dict[str, float]:
    totals: dict[str, float] = {}
    for entry in active_entries(content, team, round_number):
        row = item(content, entry.get("program") or "") or {}
        for kpi, delta in ((row.get("effects") or {}).get("kpi_effects") or {}).items():
            totals[kpi] = totals.get(kpi, 0.0) + float(delta) * _entry_multiplier(entry)
    return totals


def apply_decisions(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    decisions: list[dict[str, Any]],
    planned_buys: set[str],
    spend,
) -> None:
    """Validate and commit this round's planned programs (one-off cost, starts next round)."""
    raw = block(content)
    programs = [d["program"] for d in decisions if isinstance(d, dict) and "program" in d]
    if not programs:
        return
    if raw is None:
        raise ProgramError("this case does not include IT Powerhouse programs")
    max_per_round = int(raw.get("max_per_round") or 2)
    if len(programs) > max_per_round:
        raise ProgramError(f"commit at most {max_per_round} programs per round")
    if len(set(programs)) != len(programs):
        raise ProgramError("buy the same program at most once per round")
    if not isinstance(getattr(team, "programs", None), list):
        team.programs = []
    owned_or_planned = set(getattr(team, "buy", {}) or {}) | set(planned_buys or set())
    parsed: list[tuple[dict[str, Any], str | None]] = []
    for decision in decisions:
        if not isinstance(decision, dict) or "program" not in decision:
            continue
        key = str(decision.get("program") or "")
        row = item(content, key)
        if row is None:
            raise ProgramError(f"program '{key}' is not in this case's Powerhouse catalogue")
        target = decision.get("target")
        target = str(target) if target not in (None, "") else None
        kind = row.get("target_kind") or "none"
        if kind == "none":
            if target:
                raise ProgramError(f"program '{row['name']}' is firm-wide and takes no target")
        elif kind == "unit":
            if not target or target not in (content.get("units") or {}):
                raise ProgramError(f"choose a unit for program '{row['name']}'")
        elif kind == "golive":
            if not target or target not in (content.get("options") or {}):
                raise ProgramError(f"choose a go-live for program '{row['name']}'")
            if target not in owned_or_planned:
                raise ProgramError(f"program '{row['name']}' needs a go-live that is live or planned this round")
        parsed.append((row, target))
    total_cost = sum(float(row["cost"]) for row, _target in parsed)
    if float(getattr(team, "budget_left", 0.0)) - total_cost < -1e-9:
        raise ProgramError(f"over budget by ${-(float(team.budget_left) - total_cost):.2f}M")
    for row, target in parsed:
        key = next(k for k, v in items(content).items() if v is row)
        spend(team, f"program {row['code']}", float(row["cost"]))
        team.programs.append({
            "program": key,
            "target": target,
            "round": round_number,
            "cost": float(row["cost"]),
            "effect_multiplier": repeat_multiplier(content, team, key),
        })


def _target_text(content: dict[str, Any], row: dict[str, Any], target: str | None, unit_labels: dict[str, str]) -> str:
    kind = row.get("target_kind") or "none"
    if kind == "none" or not target:
        return "Firm-wide"
    if kind == "unit":
        return unit_labels.get(target) or target.replace("_", " ").title()
    option = (content.get("options") or {}).get(target) or {}
    return option.get("name") or target.replace("_", " ").title()


def _live_options_for(content: dict[str, Any], team: Any, round_number: int) -> list[str]:
    return [key for key, go_live in (getattr(team, "golive", {}) or {}).items() if go_live <= round_number]


def _effect_status(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    entry: dict[str, Any],
    row: dict[str, Any],
) -> tuple[bool, str]:
    status = entry_status(content, team, entry, round_number)
    if status == "planned":
        return False, f"Starts in round {int(entry['round']) + 1}."
    if status == "expired":
        return False, f"Completed after round {int(entry['round']) + int(row.get('duration_rounds') or 1)}."
    effects = row.get("effects") or {}
    kind = row.get("target_kind") or "none"
    target = entry.get("target")
    live = _live_options_for(content, team, round_number)
    label = row.get("effect_label") or "Program active."
    # Target/condition gates for the live-capability effects.
    if effects.get("capture_bonus") or effects.get("adoption_bonus"):
        if kind == "golive":
            if target not in live:
                return False, f"No effect: target go-live {option_name(content, target)} is not live yet."
        elif kind == "unit":
            served = any(target in ((content.get("options") or {}).get(opt) or {}).get("units", []) for opt in live)
            if not served:
                return False, f"No effect: no live system serves {_target_text(content, row, target, {})} yet."
        elif not live:
            return False, "No effect: no live systems yet."
    if effects.get("alignment_bonus"):
        objective = effects.get("alignment_objective")
        min_fit = float(effects.get("alignment_min_fit", 0.0) or 0.0)
        candidates = [opt for opt in live if objective is None or (float((((content.get("options") or {}).get(opt) or {}).get("objective_fit") or {}).get(objective, 0.0) or 0.0) > 0 and float((((content.get("options") or {}).get(opt) or {}).get("objective_fit") or {}).get(objective, 0.0) or 0.0) >= min_fit)]
        if not candidates:
            return False, f"No effect: no live {str(objective or 'aligned').replace('_', ' ')}-aligned system yet."
    if effects.get("risk_slip_mitigation") or effects.get("hire_lead_reduction"):
        if effects.get("risk_slip_mitigation") and kind == "golive" and target not in live and target not in (getattr(team, "buy", {}) or {}):
            return False, "No effect: target go-live is not planned or live."
    return True, label


def option_name(content: dict[str, Any], option_key: str | None) -> str:
    if not option_key:
        return "—"
    return ((content.get("options") or {}).get(option_key) or {}).get("name") or option_key.replace("_", " ").title()


def rows_for_round(content: dict[str, Any], team: Any, round_number: int, unit_labels: dict[str, str] | None = None) -> list[dict[str, Any]]:
    labels = unit_labels or {}
    rows: list[dict[str, Any]] = []
    for entry in getattr(team, "programs", None) or []:
        row = item(content, entry.get("program") or "") or {}
        status = entry_status(content, team, entry, round_number)
        applied, note = _effect_status(content, team, round_number, entry, row)
        duration = int(row.get("duration_rounds") or 1)
        rows.append({
            "program": entry.get("program"),
            "code": row.get("code") or "",
            "name": row.get("name") or "",
            "complement": row.get("complement"),
            "complement_label": (categories(content).get(row.get("complement") or "") or {}).get("label") or "",
            "table_item": row.get("table_item") or "",
            "target": entry.get("target"),
            "target_text": _target_text(content, row, entry.get("target"), labels),
            "bought_round": int(entry.get("round") or 0),
            "works_in": _round_label(int(entry.get("round") or 0), duration),
            "cost": float(entry.get("cost") or 0.0),
            "cost_text": f"${float(entry.get('cost') or 0.0):.2f}M",
            "duration_rounds": duration,
            "effect_multiplier": _entry_multiplier(entry),
            "effect_multiplier_text": f"×{_entry_multiplier(entry):.2f}",
            "status": status,
            "status_label": {"planned": "Planned", "active": "Active", "expired": "Expired"}[status],
            "applied": applied,
            "effect_note": note,
            "effect_label": row.get("effect_label") or "",
            "calendar_title": row.get("calendar_title") or "",
            "calendar_host": row.get("calendar_host") or "",
            "calendar_place": row.get("calendar_place") or "",
            "cancelable": False,
        })
    return rows


def build_view(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    commands: list[Any],
    unit_labels: dict[str, str],
    *,
    budget_available: float,
    budget_after: float | None,
) -> dict[str, Any] | None:
    raw = block(content)
    if raw is None:
        return None
    labels = unit_labels or {}
    planned_commands: list[dict[str, Any]] = []
    for command in commands or []:
        row = command.model_dump(mode="python") if hasattr(command, "model_dump") else dict(command or {})
        if row.get("op") == "model_program":
            planned_commands.append(row)
    max_per_round = int(raw.get("max_per_round") or 2)
    planned_rows: list[dict[str, Any]] = []
    prior_planned_count: dict[str, int] = {}
    for command in planned_commands:
        key = str(command.get("program") or "")
        row = item(content, key)
        if row is None:
            continue
        target = command.get("target") or None
        # Round preview uses prior purchases plus earlier planned copies (one per program per round).
        simulated_prior = prior_count(content, team, key) + prior_planned_count.get(key, 0)
        factor = float(raw.get("repeat_multiplier", 0.6))
        floor = float(raw.get("repeat_floor", 0.25))
        multiplier = max(floor, factor ** simulated_prior)
        prior_planned_count[key] = prior_planned_count.get(key, 0) + 1
        duration = int(row.get("duration_rounds") or 1)
        planned_rows.append({
            "program": key,
            "code": row.get("code") or "",
            "name": row.get("name") or "",
            "complement": row.get("complement"),
            "complement_label": (categories(content).get(row.get("complement") or "") or {}).get("label") or "",
            "table_item": row.get("table_item") or "",
            "target": target,
            "target_text": _target_text(content, row, target, labels),
            "bought_round": round_number,
            "works_in": _round_label(round_number, duration),
            "cost": float(row.get("cost") or 0.0),
            "cost_text": f"${float(row.get('cost') or 0.0):.2f}M",
            "duration_rounds": duration,
            "effect_multiplier": multiplier,
            "effect_multiplier_text": f"×{multiplier:.2f}",
            "status": "planned",
            "status_label": "Planned for next round",
            "applied": False,
            "effect_note": "Starts when this round closes. Cancel before close at no charge.",
            "effect_label": row.get("effect_label") or "",
            "repeat_count": simulated_prior,
            "repeat_note": (
                f"Bought before ({simulated_prior} prior). Repeating counts for {multiplier:.2f}× this time."
                if simulated_prior else ""
            ),
            "calendar_title": row.get("calendar_title") or "",
            "calendar_host": row.get("calendar_host") or "",
            "calendar_place": row.get("calendar_place") or "",
            "cancelable": True,
        })
    owned_rows = rows_for_round(content, team, round_number, labels)
    planned_cost = sum(float(row["cost"]) for row in planned_rows)
    planned_cost_dollars = planned_cost * 1_000_000
    budget_after_dollars = float(budget_after if budget_after is not None else budget_available)
    remaining = max(0, max_per_round - len(planned_rows))
    active_count = sum(1 for row in owned_rows if row["status"] == "active")
    expired_count = sum(1 for row in owned_rows if row["status"] == "expired")
    planned_count = len(planned_rows)
    remaining_budget_musd = max(0.0, (float(budget_available) - planned_cost_dollars) / 1_000_000)
    # Target options come only from this team's real plan/live estate.
    golive_keys: list[str] = []
    for opt_key, go_live in (getattr(team, "golive", {}) or {}).items():
        if opt_key in (content.get("options") or {}) and opt_key not in golive_keys:
            golive_keys.append(opt_key)
    for command in commands or []:
        row = command.model_dump(mode="python") if hasattr(command, "model_dump") else dict(command or {})
        if row.get("op") == "model_buy" and row.get("option") in (content.get("options") or {}):
            if row["option"] not in golive_keys:
                golive_keys.append(row["option"])
    target_options = {
        "unit": [{"key": key, "label": labels.get(key) or (content.get("display", {}).get("unit_codes") or {}).get(key) or key.replace("_", " ").title()} for key in (content.get("units") or {})],
        "golive": [{"key": key, "label": option_name(content, key)} for key in golive_keys],
    }
    catalogue = []
    for key, row in items(content).items():
        category = categories(content).get(row.get("complement") or "") or {}
        catalogue.append({
            "key": key,
            "code": row.get("code") or "",
            "name": row.get("name") or "",
            "complement": row.get("complement"),
            "complement_label": category.get("label") or "",
            "table_item": row.get("table_item") or "",
            "target_kind": row.get("target_kind") or "none",
            "target_label": row.get("target_label") or ("Which go-live?" if row.get("target_kind") == "golive" else "Which unit?" if row.get("target_kind") == "unit" else "Firm-wide"),
            "duration_rounds": int(row.get("duration_rounds") or 1),
            "duration_text": "1 round" if int(row.get("duration_rounds") or 1) == 1 else f"{int(row.get('duration_rounds') or 1)} rounds",
            "cost": float(row.get("cost") or 0.0),
            "cost_text": f"${float(row.get('cost') or 0.0):.2f}M",
            "what": row.get("what") or "",
            "involves": list(row.get("involves") or []),
            "effect_label": row.get("effect_label") or "",
            "calendar_title": row.get("calendar_title") or "",
            "calendar_host": row.get("calendar_host") or "",
            "calendar_place": row.get("calendar_place") or "",
        })
    calendar = []
    for row in planned_rows + owned_rows:
        if row["status"] == "expired":
            continue
        target = row.get("target")
        kind = ((item(content, row.get("program") or "") or {}).get("target_kind") or "none")
        if kind == "unit" and target:
            invited = [labels.get(target) or _target_text(content, {}, target, labels)]
        elif kind == "golive" and target:
            opt_units = ((content.get("options") or {}).get(target) or {}).get("units") or []
            invited = [labels.get(unit) or unit.replace("_", " ").title() for unit in opt_units]
        else:
            invited = [labels.get(unit) or unit.replace("_", " ").title() for unit in (content.get("units") or {})]
        calendar.append({
            "program": row.get("program"),
            "code": row.get("code"),
            "name": row.get("name"),
            "title": row.get("calendar_title") or row.get("name"),
            "host": row.get("calendar_host") or "",
            "place": row.get("calendar_place") or "",
            "phase": row.get("status"),
            "phase_label": {"planned": "Starting next round", "active": "Running this round", "expired": "Completed"}.get(row.get("status"), row.get("status_label")),
            "when": row.get("works_in") or "",
            "target_text": row.get("target_text") or "",
            "invited": invited,
            "invited_text": ", ".join(invited),
            "note": "Derived from your programs and units; invitations and attendance are narrative and non-scoring.",
        })
    return {
        "intro": raw.get("intro") or "",
        "note": raw.get("note") or "",
        "max_per_round": max_per_round,
        "repeat_multiplier": float(raw.get("repeat_multiplier", 0.6)),
        "repeat_floor": float(raw.get("repeat_floor", 0.25)),
        "categories": [{"key": key, "label": row.get("label") or key.title(), "description": row.get("description") or ""} for key, row in categories(content).items()],
        "items": catalogue,
        "planned": planned_rows,
        "owned": owned_rows,
        "rows": planned_rows + owned_rows,
        "calendar": calendar,
        "target_options": target_options,
        "planned_count": planned_count,
        "remaining_slots": remaining,
        "max_per_round_text": f"Programs this round: {planned_count} of {max_per_round}",
        "planned_cost": planned_cost,
        "planned_cost_text": f"${planned_cost:.2f}M",
        "budget_available_dollars": float(budget_available),
        "budget_available_text": f"${float(budget_available) / 1_000_000:.2f}M",
        "budget_after_dollars": budget_after_dollars,
        "budget_after_text": f"${budget_after_dollars / 1_000_000:.2f}M",
        "budget_left_musd": remaining_budget_musd,
        "budget_left_text": f"${remaining_budget_musd:.2f}M",
        "active_count": active_count,
        "expired_count": expired_count,
        "round": round_number,
    }


def apply_record_effects(content: dict[str, Any], team: Any, round_number: int, record: dict[str, Any], why: dict[str, Any]) -> dict[str, float]:
    deltas = kpi_effects(content, team, round_number)
    applied: dict[str, float] = {}
    rules = content["kpis"]["rules"]
    for kpi, delta in deltas.items():
        if kpi not in record or kpi not in rules or not delta:
            continue
        rule = rules[kpi]
        base, best = float(rule["base"]), float(rule["best"])
        value = float(record[kpi]) + delta
        if max(abs(base), abs(best)) <= 1.0:
            value = max(0.0, min(1.0, value))
        else:
            value = max(0.0, value)
        record[kpi] = value
        applied[kpi] = applied.get(kpi, 0.0) + delta
        if isinstance(why, dict) and isinstance(why.get(kpi), dict):
            why[kpi]["value"] = value
            why[kpi]["program_delta"] = why[kpi].get("program_delta", 0.0) + delta
    return applied
