"""Student-facing transformation view (P2 S5).

Display copy comes from the pack and the case catalogue. Figures use the same
decision rules the round runs. The screen prints these strings.
"""

from __future__ import annotations

import copy
import re
from typing import Any

from app.api.words import humanize
from app.transformation import ch2, ch9, challenges, inbox, lab, programs
from app.transformation.catalogue import product_details
from app.transformation.map import build_enterprise_map
from app.transformation.governance import (
    build_view as build_governance_view,
    pending_policy,
)
from app.transformation.model import DecisionError, apply_decisions, delivery_lead, effective_use, unlock_ok
from app.transformation.objectives import (
    build_view as build_objectives_view,
    gate_ok,
    gate_why,
    label_for,
    option_gate,
    pending_selection,
)
from app.transformation.runtime import _known, model_decisions


def whole_dollars(millions: float) -> int:
    """Model money is millions of dollars. The student view uses whole dollars."""
    return round(millions * 1_000_000)


def dollar_text(amount: int | float) -> str:
    return f"${round(amount):,}"


def format_measure(spec: dict[str, Any], value: float) -> str:
    """One measure, in the unit the pack names. money_millions is scaled; nothing else is."""
    fmt = spec["format"]
    if fmt == "money_millions":
        return dollar_text(whole_dollars(value))
    if fmt == "percent":
        return f"{value * 100:.1f}%"
    if fmt == "days":
        shown = round(float(value), 1)
        number = f"{shown:.0f}" if shown == round(shown) else f"{shown:.1f}"
        return f"{number} day" if shown == 1 else f"{number} days"
    if fmt == "number":
        return f"{float(value):.2f}"
    if fmt == "quantity":
        return f"{float(value):.1f} {spec['unit']}"
    raise ValueError(f"unknown measure format {fmt}")


def student_problem(message: str, budget_left: float) -> str:
    """The engine's refusal, without the team id or the $M unit."""
    if message.startswith("Implementation · "):
        return message
    if message == "Scorecard weights are locked from round 3.":
        return message
    if message in {"Choose one of the six systems in the invoice exercise.",
                   "Choose one of the eight systems in the productivity exercise.",
                   "This add-on cannot be used with the selected system."}:
        return message
    if "over transformation budget" in message or "over budget" in message:
        match = re.search(r"by \$([0-9]+(?:\.[0-9]+)?)M", message)
        short = whole_dollars(float(match.group(1))) if match else whole_dollars(max(0.0, -budget_left))
        return f"These decisions cost {dollar_text(short)} more than the transformation budget."
    if "strategy cannot be changed now" in message:
        return "The strategy is locked for this round. It can be changed only within the allowed change window."
    if "IS objectives cannot be changed now" in message:
        return "The IS objectives are locked for this round. They can be changed only within the allowed change window."
    if "is already bought" in message:
        return "One of these systems is already in your plan."
    if "not available yet:" in message and "IS objective" in message:
        reason = message.split("not available yet:", 1)[1].strip().rstrip(".")
        return f"{reason}. Choose it in Strategy first."
    if "IS objective" in message or "IS objectives" in message:
        reason = message.split(": ", 1)[1] if ": " in message else message
        reason = reason.strip().rstrip(".")
        return (reason[:1].upper() + reason[1:] + ".") if reason else "Check the IS objectives choice."
    if (
        "governance" in message.lower()
        or "master-data matching" in message.lower()
        or "data ownership" in message.lower()
        or "audit cadence" in message.lower()
        or "quality gate" in message.lower()
        or "access to data" in message.lower()
        or "record retention" in message.lower()
    ):
        reason = message.split(": ", 1)[1] if ": " in message else message
        reason = reason.strip().rstrip(".")
        return (reason[:1].upper() + reason[1:] + ".") if reason else "Check the governance policy."
    if any(token in message.lower() for token in (
        "supply-chain", "signal sharing", "collaboration channel", "collaborative planning",
        "share demand forecasts", "supply-chain demand signals",
    )):
        reason = message.split(": ", 1)[1] if ": " in message else message
        reason = reason.strip().rstrip(".")
        return (reason[:1].upper() + reason[1:] + ".") if reason else "Check the supply-chain demand-signal choice."
    if "not available yet:" in message:
        why = message.split("not available yet:", 1)[1].strip()
        if why:
            return f"A system is not available yet. {why[:1].upper()}{why[1:]}"
        return "A system is not available yet."
    if "not an option" in message:
        return "One of these systems is not in the catalog."
    if "not a role" in message:
        return "One of these roles is not in the case."
    if "not a data area" in message:
        return "One of these data areas is not in the case."
    if "choose a rollout" in message:
        return "Choose a rollout approach and a cut-over from the list."
    return "These decisions were not accepted. Check each choice and try again."


def coerce_shares(commands: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """JSON has no float, so a share of 1 arrives as an int. The command model wants a float."""
    out = []
    for command in commands:
        item = dict(command)
        for field in ("train", "licences"):
            value = item.get(field)
            if type(value) is int:
                item[field] = float(value)
        out.append(item)
    return out


def _slip_text(content: dict[str, Any], key: str, hires: dict[str, int]) -> str | None:
    promised, actual, missing = delivery_lead(content, key, hires)
    if actual == promised or not missing:
        return None
    names = [content["hires"][item]["name"] for item in missing]
    extra = actual - promised
    unit = "round" if extra == 1 else "rounds"
    return f"This slips by {extra} {unit} unless the team has {' and '.join(names)}."


def _data_links(content: dict[str, Any]) -> dict[str, list[str]]:
    """Application/option names whose capabilities depend on each data entity."""
    entities = list(content["data"]["entities"])
    out: dict[str, list[str]] = {entity: [] for entity in entities}
    caps = content["data"].get("cap_entity") or {}
    for option in content["options"].values():
        name = option.get("name")
        if not name:
            continue
        for cap, level in (option.get("caps") or {}).items():
            if not level:
                continue
            deps = caps.get(cap) or []
            targets = entities if "ALL" in deps else [entity for entity in deps if entity in out]
            for entity in targets:
                if name not in out[entity]:
                    out[entity].append(name)
    return {entity: sorted(names) for entity, names in out.items()}


def _data_actions(content: dict[str, Any]) -> dict[str, dict[str, str]]:
    data = content["data"]
    audit = dollar_text(whole_dollars(data["audit_cost"]))
    cleanse = dollar_text(whole_dollars(data["cleanse_cost"]))
    removed = round((1 - data["cleanse_factor"]) * 100)
    stop = data["cleanse_stop"] * 100
    stop_text = f"{stop:.0f}%" if stop == round(stop) else f"{stop:.1f}%"
    drift = data["ungoverned_drift"] * 100
    drift_text = f"{drift:.0f}" if drift == round(drift) else f"{drift:.1f}"
    return {
        "audit": {"cost_text": audit, "effect": f"An audit costs {audit} and reveals the error rate."},
        "cleanse": {
            "cost_text": cleanse,
            "effect": (
                f"Cleansing costs {cleanse} per round while the error is above {stop_text}, "
                f"and removes {removed}% of the remaining error each round."
            ),
        },
        "govern": {"effect": f"Without governance, the error grows by {drift_text} points per round."},
    }


def _history(content: dict[str, Any], history: list[tuple[int, dict[str, Any]]]) -> list[dict[str, Any]]:
    display = content["display"]
    measures = display["measures"]
    market_keys = list(display["market"])
    other_keys = [key for key in content["scoring"]["kpis"] if key not in market_keys]

    def line(record: dict[str, Any], key: str) -> dict[str, str] | None:
        value = record.get(key)
        if value is None:
            return None
        spec = measures[key]
        return {"name": spec["name"], "text": format_measure(spec, value)}

    rows = []
    for round_number, record in history:
        firm = record.get("firm_score")
        stored = record.get("perspectives") or {}
        perspectives = []
        for key in content["scoring"]["perspectives"]:
            if key not in stored:
                continue
            perspectives.append({
                "name": display["perspectives"][key],
                "text": format_measure({"format": "percent"}, stored[key]),
            })
        row = {
            "round": round_number,
            "firm_score": format_measure({"format": "percent"}, firm) if firm is not None else None,
            "perspectives": perspectives,
            "market": [item for item in (line(record, key) for key in market_keys) if item is not None],
            "measures": [item for item in (line(record, key) for key in other_keys) if item is not None],
        }
        if isinstance(record.get("competitive_advantage"), dict):
            row["competitive_advantage"] = record["competitive_advantage"]
        if isinstance(record.get("audit_report"), dict):
            row["audit_report"] = record["audit_report"]
        if isinstance(record.get("governance_policy"), dict):
            row["governance_policy"] = record["governance_policy"]
        if isinstance(record.get("bullwhip"), dict):
            row["bullwhip"] = record["bullwhip"]
        if isinstance(record.get("crm"), dict):
            row["crm"] = record["crm"]
        if isinstance(record.get("system_types"), dict):
            row["system_types"] = record["system_types"]
        if isinstance(record.get("request_responses"), list):
            row["request_responses"] = record["request_responses"]
        if isinstance(record.get("programs"), list):
            row["programs"] = record["programs"]
        if isinstance(record.get("lab"), list):
            row["lab"] = record["lab"]
        if isinstance(record.get("challenges"), list):
            row["challenges"] = record["challenges"]
        rows.append(row)
    return rows


def build_student_view(
    content: dict[str, Any],
    *,
    round_number: int,
    revision: int,
    locked: bool,
    commands: list[dict[str, Any]],
    team: Any,
    history: list[tuple[int, dict[str, Any]]],
    unit_labels: dict[str, str],
    competition_state: dict[str, Any] | None = None,
    initial_strategy: str = "cost_leadership",
    completed: bool = False,
) -> dict[str, Any]:
    """The marketplace payload. `team` is the state before this round's decisions."""
    display = content["display"]
    competition_mode = isinstance(content.get("competition"), dict)
    if completed:
        available = team.budget_left
    elif competition_mode:
        available = team.budget_left + float(content["competition"]["constants"]["finance"]["transformation_budget_per_round"])
    else:
        available = team.budget_left + content["budget_per_round"]
    projected: float | None = None
    problem: str | None = None
    trial = copy.deepcopy(team)
    try:
        decisions = model_decisions(commands)
        _known(content, decisions)
        if completed:
            projected = available
        elif competition_mode:
            from app.transformation.competition_runtime import preview_budget
            projected = preview_budget(content, competition_state, round_number, team, decisions,
                                       initial_strategy=initial_strategy)
            problem = None
        else:
            apply_decisions(content, trial, round_number, decisions)
            projected = trial.budget_left
    except DecisionError as exc:
        problem = student_problem(str(exc), trial.budget_left)
    staff = trial.hires if projected is not None else team.hires
    need_names = {item["id"]: item["name"] for item in display["needs"]}
    pending_objectives = pending_selection(content, commands)
    pending_governance = pending_policy(content, commands)
    pending_supply_chain = ch9.pending_policy(content, commands)
    gate_team = copy.deepcopy(team)
    if pending_objectives is not None:
        gate_team.objectives = list(pending_objectives)
    probe_E: dict[str, float] = {}
    if competition_mode:
        probe_E = dict(getattr(team, "E", {}) or {})
    elif ch2.block(content) is not None or ch9.block(content) is not None:
        probe_team = copy.deepcopy(trial if projected is not None else team)
        probe_E, _probe_fit = effective_use(content, probe_team, round_number)
    system_types_view = ch2.role_state(content, team, round_number, probe_E) if ch2.block(content) is not None else None
    inbox_view = (inbox.build_view(content, team, round_number, commands, include_requests=not competition_mode)
                  if inbox.block(content) is not None else None)
    challenges_view = challenges.build_view(content, team, round_number, commands) if challenges.block(content) is not None else None
    lab_team = trial if projected is not None else copy.deepcopy(team)
    if lab.block(content) is not None:
        lab_view = lab.build_view(content, lab_team, round_number, unit_labels)
    else:
        lab_view = None

    options = []
    for option_key, option in content["options"].items():
        ok, why = unlock_ok(content, option_key, gate_team, round_number)
        live_round = team.golive.get(option_key)
        if live_round is not None and live_round <= (round_number if completed else round_number - 1):
            status = "live"
        elif live_round is not None:
            status = "ordered"
        elif ok:
            status = "available"
        else:
            status = "locked"
        if status == "live":
            status_text = f"Live since round {live_round}"
        elif status == "ordered":
            status_text = f"On order, goes live in round {live_round}"
        elif status == "available":
            status_text = "Available"
        else:
            gate = option_gate(content, option_key)
            gate_text = gate_why(content, gate) if gate else ""
            if gate_text and not gate_ok(gate, gate_team.objectives):
                status_text = f"{gate_text}. Choose it in Strategy."
            else:
                status_text = why or "Not available yet"
        gate = option_gate(content, option_key)
        gate_text = gate_why(content, gate) if gate else ""
        gate_keys = list((gate.get("all_of") or []) + (gate.get("any_of") or [])) if gate else []
        units = []
        for unit in option["units"]:
            label = unit_labels.get(unit)
            if not label or "_" in label:
                raise ValueError(f"unit {unit} has no student name")
            units.append(label)
        fit = option["fit"]
        adopted = team.adopt.get(option_key, 0.0)
        lead = int(option["lead"])
        asset_class = option.get("asset_class") or "infrastructure"
        role_tags = list(((content.get("crm") or {}).get("role_tags") or {}).get(option_key, []))
        role_tooltip = ""
        if ch2.block(content) is not None:
            role_tags.extend(ch2.option_role_tags(
                content, option_key, system_types_view,
                include_derived=option_key in (team.golive or {}),
            ))
            role_tooltip = ch2.option_role_tooltip(content, option_key, system_types_view)
        role_tags = list(dict.fromkeys(role_tags))
        options.append({
            "key": option_key,
            "label": option["name"],
            **product_details(content, option_key, gate_team, round_number),
            "need": option["need"],
            "need_name": need_names[option["need"]],
            "category_name": option.get("category") or need_names[option["need"]],
            "asset_class": asset_class,
            "asset_class_label": display.get("asset_classes", {}).get(asset_class, asset_class.title()),
            "kind_label": display["kinds"][option["kind"]],
            "risk_label": display["risks"][option["risk"]],
            "capex_text": dollar_text(whole_dollars(option["capex"])),
            "capex_note": f"capital cost, paid in equal parts over {lead} round{'s' if lead != 1 else ''}",
            "opex_text": f"{dollar_text(whole_dollars(option['opex']))} operating cost per round from go-live",
            "opex_note": f"starts at go-live (round {round_number + lead}); charged every round while live",
            "golive_round": round_number + lead,
            "capex": option["capex"],
            "opex": option["opex"],
            "pool": sum(content["units"][unit]["headcount"] for unit in option["units"]),
            "user_pool": sum(content["units"][unit]["pool"] for unit in option["units"]),
            "lead": lead,
            "lead_text": f"{lead} round" if lead == 1 else f"{lead} rounds",
            "fit_text": "Catalog fit is not scored for this system" if fit is None else f"Catalog fit {fit:.2f}",
            "capabilities": [
                {"label": humanize(cap), "level_text": f"{level * 100:.0f}%"}
                for cap, level in option["caps"].items()
            ],
            "units": units,
            "status": status,
            "status_text": status_text,
            "objective_gate": gate_text or None,
            "objective_gate_keys": gate_keys,
            "role_tags": role_tags,
            "system_roles": list(option.get("system_roles") or []),
            "role_tooltip": role_tooltip,
            "requires_objectives": [label_for(content, key) for key in gate_keys],
            "slip_text": _slip_text(content, option_key, staff) if status == "available" else None,
            "adoption_text": f"In use by {adopted * 100:.1f}% of the people it serves" if adopted > 0 else None,
        })

    enterprise_map = build_enterprise_map(
        content,
        team=trial if projected is not None else team,
        round_number=round_number,
        options=options,
        history=history,
        unit_labels=unit_labels,
        commands=commands,
        unlock_ok=unlock_ok,
    )
    supply_chain_view = None
    diagnostics: dict[str, Any] = {}
    if ch9.block(content) is not None:
        supply_chain_view = ch9.build_view(
            content, team, round_number, probe_E, pending=pending_supply_chain,
        )
        if supply_chain_view is not None:
            diagnostics["bullwhip"] = supply_chain_view["bullwhip"]
            diagnostics["crm"] = supply_chain_view["crm"]
    if system_types_view is not None:
        diagnostics["system_types"] = system_types_view
    if lab_view is not None:
        diagnostics["lab"] = lab.map_diagnostics(content, lab_team, round_number)
    if diagnostics:
        enterprise_map["diagnostics"] = diagnostics

    platform = display["platforms"].get(team.platform)
    if not platform:
        raise ValueError(f"platform {team.platform} has no student name")
    available_dollars = whole_dollars(available)
    after_dollars = whole_dollars(projected) if projected is not None else None
    fields = content.get("decision_fields") or {}
    training_fields = fields.get("training") or {}

    def _cost_text(amount: float) -> str:
        return dollar_text(whole_dollars(amount))

    decision_fields = {
        "tiers": [
            {
                "key": key,
                "label": row["label"],
                "cost_multiplier": row["cost_multiplier"],
                "cost_text": "Same cost" if row["cost_multiplier"] == 1 else f"Cost × {row['cost_multiplier']:g}",
            }
            for key, row in fields.get("tiers", {}).items()
        ],
        "addon_scale": dict(fields.get("addon_scale") or {"min": 0, "max": 100, "step": 5}),
        "addons": [
            {
                "key": key, "label": row["label"],
                "description": row.get("description", ""),
                "capex": row["capex"], "opex": row["opex"],
                "capex_text": _cost_text(row["capex"]),
                "opex_text": f"{_cost_text(row['opex'])} per round",
                "exclude_needs": list(row.get("exclude_needs") or []),
                "levels": [
                    {"min": int(band["min"]), "max": int(band["max"]),
                     "label": band["label"], "description": band["description"]}
                    for band in row.get("levels", [])
                ],
            }
            for key, row in fields.get("addons", {}).items()
        ],
        "training": {
            "formats": [
                {"key": key, "label": row["label"], "cost_multiplier": row["cost_multiplier"]}
                for key, row in training_fields.get("formats", {}).items()
            ],
            "providers": [
                {"key": key, "label": row["label"], "cost_multiplier": row["cost_multiplier"]}
                for key, row in training_fields.get("providers", {}).items()
            ],
            "baseline": dict(training_fields.get("baseline", {})),
            "hours_min": training_fields.get("hours_min", 2),
            "hours_max": training_fields.get("hours_max", 40),
            "practice_min": training_fields.get("practice_min", 0),
            "practice_max": training_fields.get("practice_max", 100),
            "coach_min": training_fields.get("coach_min", 0),
            "coach_max": training_fields.get("coach_max", 100),
            "existing_per_user": training_fields.get("existing_per_user", 0.0),
            "existing_per_user_text": _cost_text(training_fields.get("existing_per_user", 0.0)),
            "cost_weights": {
                "hours": training_fields.get("weights", {}).get("hours_cost", 0.0),
                "practice": training_fields.get("weights", {}).get("practice_cost", 0.0),
                "coach": training_fields.get("weights", {}).get("coach_cost", 0.0),
            },
            "cost_min": training_fields.get("cost_min", 0.4),
            "cost_cap": training_fields.get("cost_cap", 4.0),
            "levels": {
                axis: [
                    {"min": int(band["min"]), "max": int(band["max"]),
                     "label": band["label"], "description": band["description"]}
                    for band in bands
                ]
                for axis, bands in (training_fields.get("levels") or {}).items()
            },
        },
        "rollout_assets": [
            {
                "key": key, "label": row["label"],
                "description": row.get("description", ""),
                "cost_max": row["cost_max"],
                "cost_max_text": _cost_text(row["cost_max"]),
            }
            for key, row in fields.get("rollout_assets", {}).items()
        ],
    }
    return {
        "enabled": True,
        "round": round_number,
        "total_rounds": content["rounds"],
        "revision": revision,
        "locked": locked,
        "budget": {
            "available": available_dollars,
            "available_text": dollar_text(available_dollars),
            "after_decisions": after_dollars,
            "after_decisions_text": dollar_text(after_dollars) if after_dollars is not None else None,
            "per_round_text": dollar_text(whole_dollars(content["budget_per_round"])),
            "problem": problem,
            "capital_note": "Capital cost is paid in equal parts over the system's lead time, starting this round.",
            "operating_note": "Operating cost per round starts at go-live and is charged every round while the system remains live.",
        },
        "needs": [{"id": item["id"], "name": item["name"]} for item in display["needs"]],
        "options": options,
        "rollouts": [
            {
                "key": key,
                "label": row["name"],
                "training_text": "No training cost" if row["training_per_user"] == 0
                else f"{dollar_text(whole_dollars(row['training_per_user']))} per person",
                "training_per_user": row["training_per_user"],
            }
            for key, row in content["rollout"].items()
        ],
        "cutovers": [
            {
                "key": key,
                "label": row["name"],
                "capital_text": "Same capital cost" if row["capex_multiplier"] == 1 else f"Capital cost × {row['capex_multiplier']:g}",
                "capex_multiplier": row["capex_multiplier"],
            }
            for key, row in content["cutover"].items()
        ],
        "hires": [
            {
                "key": key,
                "label": row["name"],
                "count": team.hires.get(key, 0),
                "cost_text": f"{dollar_text(whole_dollars(row['cost']))} per person each round",
            }
            for key, row in content["hires"].items()
        ],
        "hiring_note": "Pay is charged every round for everyone in the role, including people hired in earlier rounds. A hire this round is added to that number.",
        "data": [
            {
                "entity": entity,
                "label": display["entities"][entity]["name"],
                "symptom": None if entity in team.audited else display["entities"][entity]["symptom"],
                "error_text": f"{team.err[entity] * 100:.1f}%" if entity in team.audited else None,
                "audited": entity in team.audited,
                "cleansing": entity in team.cleansing,
                "governed": entity in team.governed,
                "linked_systems": _data_links(content).get(entity, []),
            }
            for entity in content["data"]["entities"]
        ],
        "data_actions": _data_actions(content),
        "platform": {"label": platform},
        "decision_fields": decision_fields,
        **({"objectives": objectives_view} if (objectives_view := build_objectives_view(
            content, team, round_number, history, pending=pending_objectives,
        )) is not None else {}),
        **({"governance": governance_view} if (governance_view := build_governance_view(
            content, team, round_number, pending=pending_governance,
            estate_team=trial if projected is not None else team,
        )) is not None else {}),
        **({"supply_chain": supply_chain_view} if supply_chain_view is not None else {}),
        **({"system_types": system_types_view} if system_types_view is not None else {}),
        **({"inbox": inbox_view} if inbox_view is not None else {}),
        **({"challenges": challenges_view} if challenges_view is not None else {}),
        **({"programs": programs_view} if (programs_view := programs.build_view(
            content, team, round_number, commands, unit_labels,
            budget_available=available_dollars, budget_after=after_dollars,
        )) is not None else {}),
        **({"lab": lab_view} if lab_view is not None else {}),
        "map": enterprise_map,
        "decisions": commands,
        "history": _history(content, history),
    }
