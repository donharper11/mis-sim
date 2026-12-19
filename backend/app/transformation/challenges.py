"""Pack 0.8.0 Chapter 4: ethics and social challenges in round play.

The pack authors 13 challenges across rounds 1-10 (one or two per round) covering all seven
moral dimensions from design/16. A structured `model_challenge_response` sheet command picks
one offered response plus an optional non-scoring note. At round close the deterministic
engine applies the selected response's real effects: one-off budget cost, planned-release
delay, NPS/trust, adoption, staff turnover, data-error adjustments and bounded KPI deltas.
The engine never scores free-text notes; AI narration is optional and not required here.
"""

from __future__ import annotations

import re
from typing import Any, Callable

DIMENSION_KEYS = (
    "information_rights_privacy",
    "property_rights",
    "system_quality",
    "quality_of_life",
    "accountability_control",
    "ai_bias_surveillance",
    "sustainability_ewaste",
)
LEVEL_KEYS = ("operational", "tactical", "strategic")
EFFECT_KEYS = {"cost", "delay_rounds", "kpi_effects", "nps_delta", "adoption_delta", "error_adjust"}
_KEY_RE = re.compile(r"^[a-z][a-z0-9_]*$")


class ChallengeError(ValueError):
    """A challenge response the rules refuse. Nothing is applied."""


def block(content: dict[str, Any]) -> dict[str, Any] | None:
    raw = content.get("challenges")
    return raw if isinstance(raw, dict) else None


def dimensions(content: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = block(content)
    return (raw or {}).get("dimensions") or {}


def authoring(content: dict[str, Any]) -> list[dict[str, Any]]:
    raw = block(content)
    return list((raw or {}).get("challenges") or [])


def find_challenge(content: dict[str, Any], key: str) -> dict[str, Any] | None:
    return next((row for row in authoring(content) if row.get("id") == key), None)


def find_response(challenge: dict[str, Any], key: str) -> dict[str, Any] | None:
    return next((row for row in (challenge.get("responses") or []) if row.get("key") == key), None)


def arrived(content: dict[str, Any], round_number: int) -> list[dict[str, Any]]:
    return [row for row in authoring(content) if int(row.get("round", 0)) <= round_number]


def _snake(value: Any) -> bool:
    return isinstance(value, str) and bool(_KEY_RE.fullmatch(value)) and len(value) <= 64


def _number(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float))


def level_label(content: dict[str, Any], key: str) -> str:
    return (((content.get("inbox") or {}).get("levels") or {}).get(key) or {}).get("label") or key.title()


def dimension_label(content: dict[str, Any], key: str) -> str:
    return (dimensions(content).get(key) or {}).get("label") or key.replace("_", " ").title()


def cost_text(effects: dict[str, Any] | None) -> str:
    parts: list[str] = []
    cost = float((effects or {}).get("cost") or 0.0)
    parts.append("No direct cost" if cost <= 0 else f"${cost:.3f}M")
    delay = int((effects or {}).get("delay_rounds") or 0)
    if delay:
        parts.append(f"planned releases slip {delay} round" + ("" if delay == 1 else "s"))
    return " · ".join(parts)


def _response_row(choice: dict[str, Any]) -> dict[str, Any]:
    return {
        "key": choice["key"],
        "label": choice["label"],
        "detail": choice.get("detail") or "",
        "tradeoff": choice.get("tradeoff") or "",
        "effect_text": choice.get("effect_text") or "",
        "cost_text": cost_text(choice.get("effects") or {}),
    }


def _command_dict(command: Any) -> dict[str, Any]:
    if hasattr(command, "model_dump"):
        return command.model_dump(mode="python")
    return dict(command) if isinstance(command, dict) else {}


def validate_block(content: dict[str, Any]) -> None:
    """Authoring-time checks: schema, tradeoffs, all dimensions and 1-2 per round."""
    raw = block(content)
    if raw is None:
        return
    if not isinstance(raw, dict):
        raise ValueError("challenges must be an object")
    for field in ("intro", "note"):
        if not str(raw.get(field) or "").strip():
            raise ValueError(f"challenges.{field} is required")
    note_max = raw.get("note_max")
    if not isinstance(note_max, int) or not 40 <= note_max <= 1000:
        raise ValueError("challenges.note_max must be an integer between 40 and 1000")
    raw_dims = raw.get("dimensions")
    if not isinstance(raw_dims, dict) or set(raw_dims) != set(DIMENSION_KEYS):
        raise ValueError(f"challenges.dimensions must contain exactly {list(DIMENSION_KEYS)}")
    for key, row in raw_dims.items():
        if not isinstance(row, dict) or not str(row.get("label") or "").strip() or not str(row.get("description") or "").strip():
            raise ValueError(f"challenges.dimensions.{key} needs a label and description")
    rounds = int(content.get("rounds", 0))
    entities = set(((content.get("data") or {}).get("entities") or {}).keys())
    kpi_rules = set(((content.get("kpis") or {}).get("rules") or {}).keys())
    rows = raw.get("challenges")
    if not isinstance(rows, list) or not rows:
        raise ValueError("challenges.challenges must not be empty")
    seen: set[str] = set()
    per_round = {rnd: 0 for rnd in range(1, rounds + 1)}
    used_dims: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("challenge rows must be objects")
        cid = row.get("id")
        if not _snake(cid) or cid in seen:
            raise ValueError(f"challenge id {cid!r} must be unique lower snake_case")
        seen.add(cid)
        rnd = row.get("round")
        if not isinstance(rnd, int) or not 1 <= rnd <= rounds:
            raise ValueError(f"challenge {cid} round must be between 1 and {rounds}")
        per_round[rnd] += 1
        chapter = row.get("chapter")
        if not isinstance(chapter, str) or "Ch 4" not in chapter:
            raise ValueError(f"challenge {cid} chapter must include Ch 4")
        if not str(row.get("linked_chapter") or "").strip():
            raise ValueError(f"challenge {cid} needs a linked_chapter tag")
        dim = row.get("moral_dimension")
        if dim not in raw_dims:
            raise ValueError(f"challenge {cid} names an unknown moral_dimension {dim!r}")
        used_dims.add(dim)
        if row.get("management_level") not in LEVEL_KEYS:
            raise ValueError(f"challenge {cid} needs a valid management_level")
        for field in ("title", "prompt"):
            if not str(row.get(field) or "").strip():
                raise ValueError(f"challenge {cid} needs {field}")
        facts = row.get("facts")
        if not isinstance(facts, list) or not facts or any(not str(item).strip() for item in facts):
            raise ValueError(f"challenge {cid} needs authored facts")
        refs = row.get("source_refs")
        if not isinstance(refs, list) or not refs or any(not _snake(ref) for ref in refs):
            raise ValueError(f"challenge {cid} needs source_refs chunks")
        responses = row.get("responses")
        if not isinstance(responses, list) or not 2 <= len(responses) <= 4:
            raise ValueError(f"challenge {cid} needs 2 to 4 response options")
        seen_choices: set[str] = set()
        has_paid = False
        has_free = False
        for choice in responses:
            if not isinstance(choice, dict):
                raise ValueError(f"challenge {cid} responses must be objects")
            ckey = choice.get("key")
            if not _snake(ckey) or ckey in seen_choices:
                raise ValueError(f"challenge {cid} response key {ckey!r} must be unique lower snake_case")
            seen_choices.add(ckey)
            for field in ("label", "detail", "tradeoff", "effect_text"):
                if not str(choice.get(field) or "").strip():
                    raise ValueError(f"challenge {cid} response {ckey} needs {field}")
            effects = choice.get("effects")
            if not isinstance(effects, dict) or not effects:
                raise ValueError(f"challenge {cid} response {ckey} needs deterministic effects")
            unknown = set(effects) - EFFECT_KEYS
            if unknown:
                raise ValueError(f"challenge {cid} response {ckey} has unknown effects {sorted(unknown)}")
            cost = effects.get("cost")
            if cost is not None and (not _number(cost) or not 0 <= float(cost) <= 0.2):
                raise ValueError(f"challenge {cid} response {ckey} cost must be between 0 and 0.2")
            delay = effects.get("delay_rounds")
            if delay is not None and (isinstance(delay, bool) or not isinstance(delay, int) or not 0 <= delay <= 3):
                raise ValueError(f"challenge {cid} response {ckey} delay_rounds must be an integer 0..3")
            nps = effects.get("nps_delta")
            if nps is not None and (not _number(nps) or not -10 <= float(nps) <= 10):
                raise ValueError(f"challenge {cid} response {ckey} nps_delta must be -10..10")
            adoption = effects.get("adoption_delta")
            if adoption is not None and (not _number(adoption) or not -0.08 <= float(adoption) <= 0.08):
                raise ValueError(f"challenge {cid} response {ckey} adoption_delta must be -0.08..0.08")
            adjusts = effects.get("error_adjust")
            if adjusts is not None:
                if not isinstance(adjusts, dict) or not adjusts:
                    raise ValueError(f"challenge {cid} response {ckey} error_adjust must be an object")
                for entity, delta in adjusts.items():
                    if entity not in entities:
                        raise ValueError(f"challenge {cid} response {ckey} adjusts unknown entity {entity!r}")
                    if not _number(delta) or not -0.05 <= float(delta) <= 0.05:
                        raise ValueError(f"challenge {cid} response {ckey} error delta must be -0.05..0.05")
            kpis = effects.get("kpi_effects")
            if kpis is not None:
                if not isinstance(kpis, dict) or not kpis:
                    raise ValueError(f"challenge {cid} response {ckey} kpi_effects must be an object")
                for kpi, delta in kpis.items():
                    if kpi not in kpi_rules:
                        raise ValueError(f"challenge {cid} response {ckey} names unknown KPI {kpi!r}")
                    limit = 10.0 if kpi == "K21_hire_days" else 2.0
                    if not _number(delta) or abs(float(delta)) > limit:
                        raise ValueError(f"challenge {cid} response {ckey} KPI delta is outside the allowed range")
            if float(cost or 0.0) > 0 or int(delay or 0) > 0:
                has_paid = True
            else:
                has_free = True
        if not has_paid or not has_free:
            raise ValueError(f"challenge {cid} needs both a paid/delayed response and a cost-free alternative")
    missing = set(DIMENSION_KEYS) - used_dims
    if missing:
        raise ValueError(f"challenges must cover every moral dimension; missing {sorted(missing)}")
    for rnd, count in per_round.items():
        if not 1 <= count <= 2:
            raise ValueError(f"round {rnd} must have 1 to 2 challenges, found {count}")


def apply_responses(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    decisions: list[dict[str, Any]],
    spend: Callable[[Any, str, float], None],
) -> list[dict[str, Any]]:
    """Validate then apply structured challenge responses atomically."""
    raw = block(content)
    if raw is None:
        if any(isinstance(d, dict) and "challenge_response" in d for d in decisions):
            raise ChallengeError("this case does not include ethics and social challenges")
        return []
    note_max = int(raw.get("note_max") or 400)
    if not isinstance(getattr(team, "challenge_responses", None), dict):
        team.challenge_responses = {}
    if not isinstance(getattr(team, "challenge_effects", None), dict):
        team.challenge_effects = {}
    seen: set[str] = set()
    parsed: list[tuple[dict[str, Any], dict[str, Any], str]] = []
    for decision in decisions:
        item = decision.get("challenge_response") if isinstance(decision, dict) else None
        if not isinstance(item, dict):
            continue
        cid = str(item.get("challenge") or "")
        challenge = find_challenge(content, cid)
        if challenge is None:
            raise ChallengeError(f"challenge '{cid}' is not in this case's challenge bank")
        if cid in seen:
            raise ChallengeError("save only one response per challenge each round")
        if int(challenge.get("round", 0)) > round_number:
            raise ChallengeError(f"challenge '{challenge['title']}' has not arrived yet")
        prior = team.challenge_responses.get(cid)
        if prior:
            raise ChallengeError(
                f"challenge '{challenge['title']}' was already answered in round {prior.get('round')}"
            )
        choice = find_response(challenge, str(item.get("choice") or ""))
        if choice is None:
            raise ChallengeError(f"choose one of the offered responses for '{challenge['title']}'")
        note = str(item.get("note") or "").strip()
        if len(note) > note_max:
            raise ChallengeError(f"the optional note must be at most {note_max} characters")
        seen.add(cid)
        parsed.append((challenge, choice, note))
    # Validation is complete; now change state.
    team.challenge_effects = {"kpi_effects": {}, "nps_delta": 0.0}
    data = content["data"]
    applied: list[dict[str, Any]] = []
    for challenge, choice, note in parsed:
        cid = challenge["id"]
        effects = choice.get("effects") or {}
        outcome: dict[str, Any] = {
            "cost": 0.0, "delay_rounds": 0, "delayed_systems": [],
            "adoption_delta": 0.0, "adoption_systems": 0,
            "error_adjust": {}, "nps_delta": 0.0, "kpi_effects": {},
        }
        cost = float(effects.get("cost") or 0.0)
        if cost:
            spend(team, f"challenge {cid}", cost)
            outcome["cost"] = cost
        for entity, raw_delta in (effects.get("error_adjust") or {}).items():
            before = float(team.err.get(entity, 0.0))
            after = max(float(data["cleanse_floor"]), min(float(data["error_ceiling"]), before + float(raw_delta)))
            team.err[entity] = after
            outcome["error_adjust"][entity] = after - before
            bucket = team.challenge_effects.setdefault("error_adjust", {})
            bucket[entity] = bucket.get(entity, 0.0) + (after - before)
        adoption_delta = float(effects.get("adoption_delta") or 0.0)
        if adoption_delta:
            changed = []
            for key in list(getattr(team, "adopt", {}) or {}):
                before = float(team.adopt.get(key, 0.0))
                after = max(0.0, min(1.0, before + adoption_delta))
                if after != before:
                    team.adopt[key] = after
                    changed.append(key)
            outcome["adoption_delta"] = adoption_delta
            outcome["adoption_systems"] = len(changed)
            outcome["adopted_keys"] = changed
        delay = int(effects.get("delay_rounds") or 0)
        if delay:
            delayed: list[str] = []
            for key, go_live in list((getattr(team, "golive", {}) or {}).items()):
                if int(go_live) > round_number:
                    team.golive[key] = int(go_live) + delay
                    if key in (getattr(team, "promised", {}) or {}):
                        team.promised[key] = int(team.promised[key]) + delay
                    delayed.append(key)
            if getattr(team, "platform_pending", None) and int(team.platform_pending[1]) > round_number:
                team.platform_pending = (team.platform_pending[0], int(team.platform_pending[1]) + delay)
            outcome["delay_rounds"] = delay
            outcome["delayed_systems"] = delayed
        nps_delta = float(effects.get("nps_delta") or 0.0)
        if nps_delta:
            team.challenge_effects["nps_delta"] = float(team.challenge_effects.get("nps_delta", 0.0)) + nps_delta
            outcome["nps_delta"] = nps_delta
        for kpi, raw_delta in (effects.get("kpi_effects") or {}).items():
            delta = float(raw_delta)
            if not delta:
                continue
            bucket = team.challenge_effects.setdefault("kpi_effects", {})
            bucket[kpi] = float(bucket.get(kpi, 0.0)) + delta
            outcome["kpi_effects"][kpi] = outcome["kpi_effects"].get(kpi, 0.0) + delta
        team.challenge_responses[cid] = {
            "challenge": cid,
            "choice": choice["key"],
            "note": note,
            "round": round_number,
            "applied": outcome,
        }
        applied.append({"challenge": cid, "choice": choice["key"]})
    return applied


def apply_kpi_effects(
    content: dict[str, Any],
    team: Any,
    record: dict[str, Any],
    why: dict[str, Any],
    round_number: int | None = None,
) -> dict[str, float]:
    """Apply response KPI and NPS/trust deltas after the KPI rules run.

    Effects are derived from the team's recorded responses for the round so a repeated
    apply_decisions/no-op call cannot double-apply or erase them.
    """
    kpi_totals: dict[str, float] = {}
    nps_total = 0.0
    for cid, response in (getattr(team, "challenge_responses", None) or {}).items():
        if round_number is not None and int(response.get("round", 0)) != round_number:
            continue
        challenge = find_challenge(content, cid)
        if challenge is None:
            continue
        choice = find_response(challenge, str(response.get("choice") or "")) or {}
        effects = choice.get("effects") or {}
        nps_total += float(effects.get("nps_delta") or 0.0)
        for kpi, delta in (effects.get("kpi_effects") or {}).items():
            kpi_totals[kpi] = kpi_totals.get(kpi, 0.0) + float(delta)
    if round_number is None:
        fallback = getattr(team, "challenge_effects", None) or {}
        nps_total += float(fallback.get("nps_delta") or 0.0)
        for kpi, delta in (fallback.get("kpi_effects") or {}).items():
            kpi_totals[kpi] = kpi_totals.get(kpi, 0.0) + float(delta)
    applied: dict[str, float] = {}
    rules = content["kpis"]["rules"]
    for kpi, raw_delta in kpi_totals.items():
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
        if isinstance(why, dict):
            entry = why.get(kpi)
            if isinstance(entry, dict):
                entry["value"] = value
                entry["challenge_delta"] = float(entry.get("challenge_delta", 0.0)) + delta
    nps_delta = float(nps_total)
    if nps_delta and "NPS" in record:
        record["NPS"] = int(max(0, min(100, round(float(record["NPS"]) + nps_delta))))
        applied["NPS"] = applied.get("NPS", 0.0) + nps_delta
        if isinstance(why, dict):
            entry = why.get("NPS")
            if not isinstance(entry, dict):
                entry = {"value": record["NPS"], "inputs": []}
                why["NPS"] = entry
            entry["value"] = record["NPS"]
            entry["challenge_delta"] = float(entry.get("challenge_delta", 0.0)) + nps_delta
    return applied


def rows_for_round(content: dict[str, Any], team: Any, round_number: int) -> list[dict[str, Any]]:
    """Enrich the responses applied in one round for the round record and Debrief."""
    rows: list[dict[str, Any]] = []
    for cid, response in (getattr(team, "challenge_responses", None) or {}).items():
        if int(response.get("round", 0)) != round_number:
            continue
        challenge = find_challenge(content, cid)
        if challenge is None:
            continue
        choice = find_response(challenge, str(response.get("choice") or "")) or {}
        effects = choice.get("effects") or {}
        outcome = response.get("applied") or {}
        rows.append({
            "id": cid,
            "round": int(response.get("round", round_number)),
            "chapter": challenge.get("chapter") or "Ch 4",
            "linked_chapter": challenge.get("linked_chapter") or "",
            "moral_dimension": challenge.get("moral_dimension") or "",
            "dimension_label": dimension_label(content, str(challenge.get("moral_dimension") or "")),
            "management_level": challenge.get("management_level") or "",
            "level_label": level_label(content, str(challenge.get("management_level") or "")),
            "title": challenge.get("title") or cid,
            "prompt": challenge.get("prompt") or "",
            "response": response.get("choice"),
            "response_label": choice.get("label") or "",
            "response_detail": choice.get("detail") or "",
            "tradeoff": choice.get("tradeoff") or "",
            "effect_text": choice.get("effect_text") or "",
            "cost_text": cost_text(effects),
            "note": response.get("note") or "",
            "source_refs": list(challenge.get("source_refs") or []),
            "applied": outcome,
            "delay_rounds": int(outcome.get("delay_rounds") or 0),
            "delayed_systems": list(outcome.get("delayed_systems") or []),
            "adoption_delta": float(outcome.get("adoption_delta") or 0.0),
            "adoption_systems": int(outcome.get("adoption_systems") or 0),
            "error_adjust": dict(outcome.get("error_adjust") or {}),
            "nps_delta": float(outcome.get("nps_delta") or 0.0),
            "kpi_effects": dict(outcome.get("kpi_effects") or {}),
        })
    rows.sort(key=lambda row: (row["round"], row["id"]))
    return rows


def build_view(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    commands: list[Any] | None = None,
) -> dict[str, Any] | None:
    """Student-facing challenge bank view: arrived challenges, saved/pending and answered."""
    raw = block(content)
    if raw is None:
        return None
    pending: dict[str, dict[str, Any]] = {}
    for command in commands or []:
        row = _command_dict(command)
        if row.get("op") == "model_challenge_response" and row.get("challenge"):
            pending[str(row["challenge"])] = row
    answers = getattr(team, "challenge_responses", None) or {}
    dim_rows = [
        {"key": key, "label": dims.get("label") or key.replace("_", " ").title(), "description": dims.get("description") or ""}
        for key, dims in dimensions(content).items()
    ]
    dim_counts = {key: {"open": 0, "pending": 0, "answered": 0, "total": 0} for key in dimensions(content)}
    rows: list[dict[str, Any]] = []
    open_count = pending_count = answered_count = 0
    for challenge in arrived(content, round_number):
        cid = challenge["id"]
        answered = answers.get(cid)
        saved = pending.get(cid)
        saved_choice = find_response(challenge, str(saved.get("choice") or "")) if saved else None
        if answered:
            status = "answered"
            choice = find_response(challenge, str(answered.get("choice") or "")) or {}
            response = {
                "challenge": cid, "choice": answered.get("choice"),
                "choice_label": choice.get("label") or "",
                "choice_detail": choice.get("detail") or "",
                "tradeoff": choice.get("tradeoff") or "",
                "effect_text": choice.get("effect_text") or "",
                "cost_text": cost_text(choice.get("effects") or {}),
                "note": answered.get("note") or "",
                "round": int(answered.get("round", round_number)),
                "pending": False,
                "applied": answered.get("applied") or {},
                "status_text": f"Answered in round {answered.get('round')}; effects were applied when that round closed.",
            }
            answered_count += 1
            dim_counts[challenge["moral_dimension"]]["answered"] += 1
        elif saved and saved_choice is not None:
            status = "pending"
            response = {
                "challenge": cid, "choice": saved_choice["key"],
                "choice_label": saved_choice.get("label") or "",
                "choice_detail": saved_choice.get("detail") or "",
                "tradeoff": saved_choice.get("tradeoff") or "",
                "effect_text": saved_choice.get("effect_text") or "",
                "cost_text": cost_text(saved_choice.get("effects") or {}),
                "note": saved.get("note") or "",
                "round": round_number,
                "pending": True,
                "applied": {},
                "status_text": f"Saved for round {round_number}; effects apply when the round closes.",
            }
            pending_count += 1
            dim_counts[challenge["moral_dimension"]]["pending"] += 1
        else:
            status = "open"
            response = None
            open_count += 1
            dim_counts[challenge["moral_dimension"]]["open"] += 1
        dim_counts[challenge["moral_dimension"]]["total"] += 1
        dimension = challenge["moral_dimension"]
        rows.append({
            "id": cid,
            "round": int(challenge["round"]),
            "chapter": challenge.get("chapter") or "Ch 4",
            "linked_chapter": challenge.get("linked_chapter") or "",
            "moral_dimension": dimension,
            "dimension_label": dimension_label(content, dimension),
            "management_level": challenge.get("management_level") or "",
            "level_label": level_label(content, str(challenge.get("management_level") or "")),
            "title": challenge.get("title") or cid,
            "prompt": challenge.get("prompt") or "",
            "facts": list(challenge.get("facts") or []),
            "source_refs": list(challenge.get("source_refs") or []),
            "responses": [_response_row(choice) for choice in challenge.get("responses") or []],
            "status": status,
            "status_text": (
                response["status_text"] if response else "Open — choose a response and save it in your sheet."
            ),
            "response": response,
            "arrived": True,
        })
    for row in rows:
        row["_sort"] = (0 if row["status"] in {"open", "pending"} else 1,
                        row["round"] if row["status"] in {"open", "pending"} else -row["round"], row["id"])
    rows.sort(key=lambda row: row.pop("_sort"))
    for entry in dim_rows:
        entry.update(dim_counts[entry["key"]])
    return {
        "intro": raw.get("intro") or "",
        "note": raw.get("note") or "",
        "note_max": int(raw.get("note_max") or 400),
        "round": round_number,
        "dimensions": dim_rows,
        "challenges": rows,
        "open_count": open_count,
        "pending_count": pending_count,
        "answered_count": answered_count,
        "total_count": len(rows),
        "summary_line": f"{open_count} open · {pending_count} saved · {answered_count} answered",
    }
