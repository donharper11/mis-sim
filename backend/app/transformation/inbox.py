"""Pack 0.8.0 Chapter 2 Inbox: management-level requests, personas and deterministic replies.

Authored requests arrive by round and are tagged operational (TPS), tactical (MIS/DSS) or
strategic (ESS). Structured responses are sheet commands (`model_request_response`) and
drive real state: a one-time cost, a bounded data-error correction and bounded KPI effects.
Free-text notes and optional AI persona replies are narration only and never score.
"""

from __future__ import annotations

import re
from typing import Any, Callable

LEVEL_KEYS = ("operational", "tactical", "strategic")
_KEY_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_EFFECT_KEYS = {"cost", "error_adjust", "kpi_effects"}


class InboxError(ValueError):
    """A request response the rules do not allow. Nothing is applied."""


def block(content: dict[str, Any]) -> dict[str, Any] | None:
    raw = content.get("inbox")
    return raw if isinstance(raw, dict) else None


def levels(content: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = block(content)
    return (raw or {}).get("levels") or {}


def personas(content: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = block(content)
    return (raw or {}).get("personas") or {}


def authoring(content: dict[str, Any]) -> list[dict[str, Any]]:
    raw = block(content)
    return list((raw or {}).get("requests") or [])


def find_request(content: dict[str, Any], key: str) -> dict[str, Any] | None:
    return next((row for row in authoring(content) if row.get("key") == key), None)


def find_choice(request: dict[str, Any], key: str) -> dict[str, Any] | None:
    return next((row for row in (request.get("choices") or []) if row.get("key") == key), None)


def arrived(content: dict[str, Any], round_number: int) -> list[dict[str, Any]]:
    return [row for row in authoring(content) if int(row.get("round", 0)) <= round_number]


def _snake(value: Any) -> bool:
    return isinstance(value, str) and bool(_KEY_RE.fullmatch(value)) and len(value) <= 64


def validate_block(content: dict[str, Any]) -> None:
    """Cross-check authored personas, levels, requests and bounded effects."""
    raw = block(content)
    if raw is None:
        return
    if not str(raw.get("intro") or "").strip():
        raise ValueError("inbox.intro is required")
    if not str(raw.get("note") or "").strip():
        raise ValueError("inbox.note is required")
    note_max = raw.get("note_max")
    if not isinstance(note_max, int) or not 40 <= note_max <= 1000:
        raise ValueError("inbox.note_max must be an integer between 40 and 1000")
    raw_levels = raw.get("levels")
    if not isinstance(raw_levels, dict) or set(raw_levels) != set(LEVEL_KEYS):
        raise ValueError(f"inbox.levels must contain exactly {list(LEVEL_KEYS)}")
    for key, row in raw_levels.items():
        if not isinstance(row, dict) or not str(row.get("label") or "").strip():
            raise ValueError(f"inbox.levels.{key} needs a label")
        if not str(row.get("system_role") or "").strip() or not str(row.get("description") or "").strip():
            raise ValueError(f"inbox.levels.{key} needs a system role and description")
    roster = raw.get("personas")
    if not isinstance(roster, dict) or not roster:
        raise ValueError("inbox.personas must not be empty")
    for key, row in roster.items():
        if not _snake(key):
            raise ValueError(f"inbox persona key {key!r} must be lower snake_case")
        if row.get("management_level") not in LEVEL_KEYS:
            raise ValueError(f"inbox.personas.{key} needs a valid management level")
        for field in ("name", "role", "unit", "function", "communication_style"):
            if not str(row.get(field) or "").strip():
                raise ValueError(f"inbox.personas.{key} needs {field}")
        facts = row.get("ground_facts")
        if not isinstance(facts, list) or not facts or any(not str(item).strip() for item in facts):
            raise ValueError(f"inbox.personas.{key} needs authored ground facts")
    requests = raw.get("requests")
    if not isinstance(requests, list) or not requests:
        raise ValueError("inbox.requests must not be empty")
    rounds = int(content.get("rounds", 0))
    entities = set((content.get("data") or {}).get("entities") or {})
    kpi_rules = set(((content.get("kpis") or {}).get("rules") or {}).keys())
    seen_requests: set[str] = set()
    seen_levels: set[str] = set()
    for row in requests:
        if not isinstance(row, dict):
            raise ValueError("inbox.requests rows must be objects")
        key = row.get("key")
        if not _snake(key) or key in seen_requests:
            raise ValueError(f"inbox request key {key!r} must be unique lower snake_case")
        seen_requests.add(key)
        rnd = row.get("round")
        if not isinstance(rnd, int) or not 1 <= rnd <= rounds:
            raise ValueError(f"inbox request {key} round must be between 1 and {rounds}")
        level = row.get("level")
        if level not in LEVEL_KEYS:
            raise ValueError(f"inbox request {key} needs a valid level")
        seen_levels.add(level)
        if row.get("persona") not in roster:
            raise ValueError(f"inbox request {key} names an unknown persona")
        for field in ("title", "prompt"):
            if not str(row.get(field) or "").strip():
                raise ValueError(f"inbox request {key} needs {field}")
        facts = row.get("facts") or []
        if not isinstance(facts, list) or any(not str(item).strip() for item in facts):
            raise ValueError(f"inbox request {key} facts must be text")
        choices = row.get("choices")
        if not isinstance(choices, list) or len(choices) < 2:
            raise ValueError(f"inbox request {key} needs at least two choices")
        seen_choices: set[str] = set()
        for choice in choices:
            ck = choice.get("key")
            if not _snake(ck) or ck in seen_choices:
                raise ValueError(f"inbox request {key} has duplicate or invalid choice {ck!r}")
            seen_choices.add(ck)
            for field in ("label", "detail", "effect_text"):
                if not str(choice.get(field) or "").strip():
                    raise ValueError(f"inbox request {key} choice {ck} needs {field}")
            effects = choice.get("effects")
            if not isinstance(effects, dict) or set(effects) - _EFFECT_KEYS:
                raise ValueError(f"inbox request {key} choice {ck} has an unsupported effect")
            cost = effects.get("cost", 0)
            if isinstance(cost, bool) or not isinstance(cost, (int, float)) or not 0 <= cost <= 0.2:
                raise ValueError(f"inbox request {key} choice {ck} cost must be between 0 and 0.2")
            errors = effects.get("error_adjust") or {}
            if not isinstance(errors, dict):
                raise ValueError(f"inbox request {key} choice {ck} error_adjust must be an object")
            for entity, delta in errors.items():
                if entity not in entities or not isinstance(delta, (int, float)) or isinstance(delta, bool) or not -0.05 <= delta <= 0.05:
                    raise ValueError(f"inbox request {key} choice {ck} has invalid data error adjustment")
            kpi_effects = effects.get("kpi_effects") or {}
            if not isinstance(kpi_effects, dict):
                raise ValueError(f"inbox request {key} choice {ck} kpi_effects must be an object")
            for kpi, delta in kpi_effects.items():
                if kpi not in kpi_rules or not isinstance(delta, (int, float)) or isinstance(delta, bool) or not -0.5 <= delta <= 0.5:
                    raise ValueError(f"inbox request {key} choice {ck} has invalid KPI effect for {kpi}")
    if seen_levels != set(LEVEL_KEYS):
        raise ValueError(f"inbox requests must include every management level; missing {sorted(set(LEVEL_KEYS) - seen_levels)}")


def cost_text(effects: dict[str, Any] | None) -> str:
    cost = float((effects or {}).get("cost") or 0.0)
    return "No direct cost" if cost <= 0 else f"${cost:.2f}M"


def _choice_row(choice: dict[str, Any]) -> dict[str, Any]:
    return {
        "key": choice["key"],
        "label": choice["label"],
        "detail": choice.get("detail") or "",
        "effect_text": choice.get("effect_text") or "",
        "cost_text": cost_text(choice.get("effects") or {}),
    }


def _command_dict(command: Any) -> dict[str, Any]:
    if hasattr(command, "model_dump"):
        return command.model_dump(mode="python")
    return dict(command) if isinstance(command, dict) else {}


def _response_payload(content: dict[str, Any], request: dict[str, Any], response: dict[str, Any], status: str, round_number: int) -> dict[str, Any]:
    choice = find_choice(request, str(response.get("choice") or "")) or {}
    return {
        "request": request["key"],
        "choice": response.get("choice"),
        "choice_label": choice.get("label") or "",
        "choice_detail": choice.get("detail") or "",
        "effect_text": choice.get("effect_text") or "",
        "cost_text": cost_text(choice.get("effects") or {}),
        "note": response.get("note") or "",
        "round": response.get("round", round_number),
        "status": status,
        "pending": status == "pending",
        "status_text": (
            f"Saved for this round; applies when round {round_number} closes."
            if status == "pending"
            else f"Answered in round {response.get('round', round_number)}; applied to state and measures."
        ),
    }


def build_view(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    commands: list[Any] | None = None,
    *,
    include_requests: bool = True,
) -> dict[str, Any] | None:
    """The student-facing Inbox payload for arrived requests and persona cards.

    Competition sections (0.9.0) hide the authored management-level requests while
    retaining the separate ethics/social challenge layer; older packs keep the Inbox.
    """
    raw = block(content)
    if raw is None:
        return None
    if not include_requests:
        persona_rows = []
        for key, meta in personas(content).items():
            level = meta.get("management_level") or "operational"
            persona_rows.append({
                "key": key,
                "name": meta.get("name") or key.replace("_", " ").title(),
                "role": meta.get("role") or "",
                "unit": meta.get("unit") or "",
                "function": meta.get("function") or "",
                "management_level": level,
                "level_label": (levels(content).get(level) or {}).get("label") or level.title(),
                "system_role": (levels(content).get(level) or {}).get("system_role") or "",
                "communication_style": meta.get("communication_style") or "",
                "ground_facts": list(meta.get("ground_facts") or []),
                "active_request": "",
                "active_request_key": "",
                "open_count": 0,
            })
        return {
            "intro": raw.get("intro") or "",
            "note": raw.get("note") or "",
            "note_max": int(raw.get("note_max") or 400),
            "round": round_number,
            "levels": [],
            "personas": persona_rows,
            "requests": [],
            "open_count": 0,
            "pending_count": 0,
            "answered_count": 0,
            "total_count": 0,
            "requests_hidden": True,
        }
    pending: dict[str, dict[str, Any]] = {}
    for command in commands or []:
        row = _command_dict(command)
        if row.get("op") == "model_request_response" and row.get("request"):
            pending[str(row["request"])] = row
    answers = getattr(team, "request_responses", {}) or {}
    arrived_rows = arrived(content, round_number)
    rows: list[dict[str, Any]] = []
    open_count = 0
    pending_count = 0
    answered_count = 0
    level_counts = {key: {"open": 0, "pending": 0, "answered": 0, "total": 0} for key in LEVEL_KEYS}
    for request in arrived_rows:
        key = request["key"]
        level = request["level"]
        meta = personas(content).get(request["persona"]) or {}
        answered = answers.get(key)
        saved = pending.get(key)
        saved_choice = find_choice(request, str(saved.get("choice") or "")) if saved else None
        if answered:
            status = "answered"
            response = _response_payload(content, request, answered, "answered", round_number)
            answered_count += 1
            level_counts[level]["answered"] += 1
        elif saved and saved_choice is not None:
            status = "pending"
            response = _response_payload(content, request, {
                "choice": saved_choice["key"],
                "note": saved.get("note") or "",
                "round": round_number,
            }, "pending", round_number)
            pending_count += 1
            level_counts[level]["pending"] += 1
        else:
            status = "open"
            response = None
            open_count += 1
            level_counts[level]["open"] += 1
        level_counts[level]["total"] += 1
        rows.append({
            "key": key,
            "round": int(request["round"]),
            "level": level,
            "level_label": (levels(content).get(level) or {}).get("label") or level.title(),
            "system_role": (levels(content).get(level) or {}).get("system_role") or "",
            "persona": request["persona"],
            "persona_name": meta.get("name") or request["persona"].replace("_", " ").title(),
            "persona_role": meta.get("role") or "",
            "persona_unit": meta.get("unit") or "",
            "management_level": meta.get("management_level") or level,
            "title": request["title"],
            "prompt": request["prompt"],
            "facts": list(request.get("facts") or []),
            "choices": [_choice_row(choice) for choice in request.get("choices") or []],
            "status": status,
            "status_text": (
                response["status_text"] if response else "Open — choose a response below."
            ),
            "response": response,
            "arrived": True,
        })
    rows.sort(key=lambda row: (0 if row["status"] in {"open", "pending"} else 1, -row["round"], row["key"]))
    persona_rows: list[dict[str, Any]] = []
    for key, meta in personas(content).items():
        level = meta.get("management_level") or "operational"
        persona_requests = [row for row in rows if row["persona"] == key]
        active = next((row for row in persona_requests if row["status"] == "open"), None)
        active = active or (persona_requests[0] if persona_requests else None)
        persona_rows.append({
            "key": key,
            "name": meta.get("name") or key.replace("_", " ").title(),
            "role": meta.get("role") or "",
            "unit": meta.get("unit") or "",
            "function": meta.get("function") or "",
            "management_level": level,
            "level_label": (levels(content).get(level) or {}).get("label") or level.title(),
            "system_role": (levels(content).get(level) or {}).get("system_role") or "",
            "communication_style": meta.get("communication_style") or "",
            "ground_facts": list(meta.get("ground_facts") or []),
            "active_request": active["title"] if active else "",
            "active_request_key": active["key"] if active else "",
            "open_count": sum(1 for row in persona_requests if row["status"] == "open"),
        })
    level_rows = []
    for key in LEVEL_KEYS:
        row = levels(content).get(key) or {}
        counts = level_counts[key]
        level_rows.append({
            "key": key,
            "label": row.get("label") or key.title(),
            "system_role": row.get("system_role") or "",
            "description": row.get("description") or "",
            "open_count": counts["open"],
            "pending_count": counts["pending"],
            "answered_count": counts["answered"],
            "total_count": counts["total"],
        })
    return {
        "intro": raw.get("intro") or "",
        "note": raw.get("note") or "",
        "note_max": int(raw.get("note_max") or 400),
        "round": round_number,
        "levels": level_rows,
        "personas": persona_rows,
        "requests": rows,
        "open_count": open_count,
        "pending_count": pending_count,
        "answered_count": answered_count,
        "total_count": len(rows),
        "requests_hidden": False,
    }


def apply_responses(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    decisions: list[dict[str, Any]],
    spend: Callable[[Any, str, float], None],
) -> list[dict[str, Any]]:
    """Apply structured `request_response` decisions to the team's state.

    All response decisions are validated before any state changes, so a refused
    response never leaves a partial answer, cost or data change behind.
    """
    if block(content) is None:
        if any("request_response" in d for d in decisions):
            raise InboxError("this case does not include Inbox requests")
        return []
    raw = block(content) or {}
    note_max = int(raw.get("note_max") or 400)
    if not isinstance(getattr(team, "request_responses", None), dict):
        team.request_responses = {}
    if not isinstance(getattr(team, "response_effects", None), dict):
        team.response_effects = {}
    seen: set[str] = set()
    parsed: list[tuple[dict[str, Any], dict[str, Any], str, dict[str, Any]]] = []
    for decision in decisions:
        response = decision.get("request_response") if isinstance(decision, dict) else None
        if not isinstance(response, dict):
            continue
        request_key = str(response.get("request") or "")
        request = find_request(content, request_key)
        if request is None:
            raise InboxError(f"request '{request_key}' is not in this case's Inbox")
        if request_key in seen:
            raise InboxError("save only one response per request each round")
        if int(request.get("round", 0)) > round_number:
            raise InboxError(f"request '{request['title']}' has not arrived yet")
        prior = team.request_responses.get(request_key)
        if prior:
            raise InboxError(f"request '{request['title']}' was already answered in round {prior.get('round')}")
        choice = find_choice(request, str(response.get("choice") or ""))
        if choice is None:
            raise InboxError(f"choose one of the offered responses for '{request['title']}'")
        note = str(response.get("note") or "").strip()
        if len(note) > note_max:
            raise InboxError(f"the optional note must be at most {note_max} characters")
        seen.add(request_key)
        parsed.append((request, choice, note, choice.get("effects") or {}))
    team.response_effects = {}
    data = content["data"]
    applied: list[dict[str, Any]] = []
    for request, choice, note, effects in parsed:
        request_key = request["key"]
        cost = float(effects.get("cost") or 0.0)
        if cost:
            spend(team, f"inbox {request_key}", cost)
        for entity, delta in (effects.get("error_adjust") or {}).items():
            capped = max(data["cleanse_floor"], min(data["error_ceiling"], team.err[entity] + float(delta)))
            team.err[entity] = capped
            bucket = team.response_effects.setdefault("error_adjust", {})
            bucket[entity] = bucket.get(entity, 0.0) + float(delta)
        for kpi, delta in (effects.get("kpi_effects") or {}).items():
            bucket = team.response_effects.setdefault("kpi_effects", {})
            bucket[kpi] = bucket.get(kpi, 0.0) + float(delta)
        team.request_responses[request_key] = {
            "request": request_key,
            "choice": choice["key"],
            "note": note,
            "round": round_number,
        }
        applied.append({"request": request_key, "choice": choice["key"]})
    return applied

def apply_kpi_effects(content: dict[str, Any], team: Any, record: dict[str, Any], why: dict[str, Any]) -> dict[str, float]:
    """Apply bounded structured-response KPI deltas after the KPI rules run."""
    effects = (getattr(team, "response_effects", None) or {}).get("kpi_effects") or {}
    applied: dict[str, float] = {}
    rules = content["kpis"]["rules"]
    for kpi, raw_delta in effects.items():
        if kpi not in record or kpi not in rules:
            continue
        delta = float(raw_delta)
        if not delta:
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
            why[kpi]["response_delta"] = delta
    return applied


def responses_for_round(content: dict[str, Any], team: Any, round_number: int) -> list[dict[str, Any]]:
    """Enrich the responses applied in one round for the round record and Debrief."""
    answers = getattr(team, "request_responses", {}) or {}
    rows: list[dict[str, Any]] = []
    for key, response in answers.items():
        if int(response.get("round", 0)) != round_number:
            continue
        request = find_request(content, key)
        if request is None:
            continue
        choice = find_choice(request, str(response.get("choice") or "")) or {}
        meta = personas(content).get(request.get("persona")) or {}
        level = request.get("level") or "operational"
        rows.append({
            "request": key,
            "title": request.get("title") or key,
            "level": level,
            "level_label": (levels(content).get(level) or {}).get("label") or level.title(),
            "system_role": (levels(content).get(level) or {}).get("system_role") or "",
            "persona": request.get("persona") or "",
            "persona_name": meta.get("name") or "",
            "persona_role": meta.get("role") or "",
            "choice": response.get("choice"),
            "choice_label": choice.get("label") or "",
            "choice_detail": choice.get("detail") or "",
            "effect_text": choice.get("effect_text") or "",
            "cost_text": cost_text(choice.get("effects") or {}),
            "note": response.get("note") or "",
            "round": int(response.get("round", round_number)),
        })
    rows.sort(key=lambda row: row["request"])
    return rows


def persona_meta(content: dict[str, Any], persona_key: str) -> dict[str, Any] | None:
    return personas(content).get(persona_key)


def deterministic_reply(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    inbox_view: dict[str, Any],
    persona_key: str,
) -> str:
    """Authored persona reply built only from authored ground facts and real engine state."""
    meta = persona_meta(content, persona_key)
    if meta is None:
        return f"{persona_key.replace('_', ' ').title()} is not part of this case's Inbox roster."
    level = meta.get("management_level") or "operational"
    level_label = (levels(content).get(level) or {}).get("label") or level.title()
    fact = (meta.get("ground_facts") or [""])[0]
    budget = float(team.budget_left) + float(content["budget_per_round"])
    requests_hidden = bool(inbox_view.get("requests_hidden"))
    if requests_hidden:
        state_parts = [f"In round {round_number}, the team has ${budget:.2f}M available."]
    else:
        state_parts = [f"In round {round_number}, the team has ${budget:.2f}M available and {int(inbox_view.get('open_count') or 0)} open Inbox request(s)."]
    if getattr(team, "kpi_hist", None):
        last = team.kpi_hist[-1]
        score = last.get("firm_score")
        if isinstance(score, (int, float)):
            state_parts.append(f"Last closed round firm score was {score * 100:.1f}%.")
    errors = getattr(team, "err", {}) or {}
    if errors:
        worst_entity = max(errors, key=lambda entity: errors[entity])
        worst = float(errors[worst_entity])
        entity_name = (((content.get("display") or {}).get("entities") or {}).get(worst_entity) or {}).get("name") or worst_entity.replace("_", " ").title()
        state_parts.append(f"The highest open data error is {entity_name} at {worst * 100:.1f}%.")
    request_rows = [row for row in inbox_view.get("requests") or [] if row.get("persona") == persona_key]
    if requests_hidden:
        state_parts.append("The dashboard reports, strategy and KPI gaps show where the firm should improve; use me for context only.")
    elif request_rows:
        active = next((row for row in request_rows if row.get("status") == "open"), None) or request_rows[0]
        response = active.get("response") or {}
        if active.get("status") == "answered":
            state_parts.append(f"You answered \"{active['title']}\" with \"{response.get('choice_label')}\" in round {response.get('round')}.")
        elif active.get("status") == "pending":
            state_parts.append(f"Your response to \"{active['title']}\" is saved for round {round_number}: \"{response.get('choice_label')}\".")
        else:
            state_parts.append(f"My request \"{active['title']}\" is waiting in your Inbox.")
    else:
        state_parts.append("I have no arrival in your Inbox yet.")
    return (
        f"{meta.get('name')} ({meta.get('role')}, {level_label} level) says: {fact} "
        + " ".join(state_parts)
        + " This authored reply is grounded in current state; it makes no recommendation and does not change the score."
    )


def grounding_facts(content: dict[str, Any], team: Any, round_number: int, inbox_view: dict[str, Any]) -> list[tuple[str, str, float | int | None, str | None]]:
    """(key, display_value, numeric_value, unit) tuples for the optional AI turn."""
    budget = float(team.budget_left) + float(content["budget_per_round"])
    facts: list[tuple[str, str, float | int | None, str | None]] = [
        ("round", f"Round {round_number}", round_number, None),
        ("capital_available", f"${budget:.2f}M", round(budget, 2), "usd_millions"),
        ("open_inbox_requests", str(int(inbox_view.get("open_count") or 0)), int(inbox_view.get("open_count") or 0), None),
    ]
    if getattr(team, "kpi_hist", None):
        score = team.kpi_hist[-1].get("firm_score")
        if isinstance(score, (int, float)):
            facts.append(("firm_score", f"{score * 100:.1f}%", round(score * 100, 1), "percent"))
    return facts
