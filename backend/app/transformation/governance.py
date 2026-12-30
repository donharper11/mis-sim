"""Laudon chapter 6: data-governance policy, recurring audit and file-silo diagnostics.

Pack 0.8.0 adds one compact firm-wide governance policy (ownership, access, quality gate,
retention and recurring audit cadence), a deterministic recurring data-quality audit
report and derived file-environment diagnostics. Packs or teams with no governance block
keep the exact 0.7.0 data-quality behaviour: drift and cleansing are unchanged, no
governance cost is charged and no audit report is produced.
"""

from __future__ import annotations

import copy
from typing import Any, Iterable


class GovernanceError(ValueError):
    """A governance choice the pack rules refuse. Nothing is applied."""


def block(content: dict[str, Any]) -> dict[str, Any] | None:
    raw = content.get("governance")
    return raw if isinstance(raw, dict) else None


def fields(content: dict[str, Any]) -> dict[str, Any]:
    return dict((block(content) or {}).get("fields") or {})


def defaults(content: dict[str, Any]) -> dict[str, str]:
    return dict((block(content) or {}).get("defaults") or {})


def policy_for_team(content: dict[str, Any], team: Any) -> dict[str, str] | None:
    """Current effective policy, or None for a pack without the governance layer."""
    if block(content) is None:
        return None
    current = dict(getattr(team, "governance", {}) or {})
    out = defaults(content)
    for key in fields(content):
        if current.get(key) in fields(content)[key].get("options", {}):
            out[key] = str(current[key])
    return out


def validate_policy(content: dict[str, Any], policy: Any) -> dict[str, str]:
    if block(content) is None:
        raise GovernanceError("this case does not use a data-governance policy")
    if not isinstance(policy, dict):
        raise GovernanceError("the governance policy must be a set of choices")
    field_specs = fields(content)
    unknown = set(policy) - set(field_specs)
    if unknown:
        raise GovernanceError("the governance policy contains an unknown choice")
    out: dict[str, str] = {}
    for key, spec in field_specs.items():
        value = policy.get(key)
        options = spec.get("options") or {}
        if value not in options:
            raise GovernanceError(f"choose a valid option for {spec.get('label') or key}")
        out[key] = str(value)
    return out


def policy_cost(content: dict[str, Any], policy: dict[str, str] | None) -> float:
    if not policy or block(content) is None:
        return 0.0
    total = 0.0
    for key, value in policy.items():
        option = (fields(content).get(key) or {}).get("options", {}).get(value) or {}
        total += float(option.get("cost") or 0.0)
    return total


def apply_policy(content: dict[str, Any], team: Any, round_number: int, policy: Any) -> dict[str, str]:
    """Validate and store a team's firm-wide governance policy."""
    chosen = validate_policy(content, policy)
    for key, value in chosen.items():
        option = fields(content)[key]["options"][value]
        for required in option.get("requires") or []:
            live = team.golive.get(required, 99) <= round_number
            if not live:
                required_name = (content.get("options") or {}).get(required, {}).get("name") or required
                label = option.get("label") or value
                raise GovernanceError(f"{label} needs {required_name} live")
    team.governance = chosen
    return chosen


def pending_policy(content: dict[str, Any], commands: Iterable[dict[str, Any]]) -> dict[str, str] | None:
    """The saved governance policy in the current sheet, when valid."""
    if block(content) is None:
        return None
    found: dict[str, str] | None = None
    count = 0
    field_keys = list(fields(content))
    for command in commands or []:
        if command.get("op") != "model_governance":
            continue
        count += 1
        try:
            found = validate_policy(content, {key: command.get(key) for key in field_keys})
        except GovernanceError:
            found = None
    return found if count == 1 else None


def _option(content: dict[str, Any], policy: dict[str, str] | None, field: str) -> dict[str, Any]:
    if not policy:
        return {}
    return dict(fields(content).get(field, {}).get("options", {}).get(policy.get(field), {}) or {})


def drift_multiplier(content: dict[str, Any], policy: dict[str, str] | None) -> float:
    """Product of the selected policy choices' drift multipliers (1.0 when neutral)."""
    if not policy or block(content) is None:
        return 1.0
    multiplier = 1.0
    for key in fields(content):
        option = _option(content, policy, key)
        if option.get("drift_multiplier") is not None:
            multiplier *= float(option["drift_multiplier"])
    return max(0.0, min(1.0, multiplier))


def cleanse_factor(content: dict[str, Any], policy: dict[str, str] | None, base: float) -> float:
    if not policy or block(content) is None:
        return float(base)
    ownership = _option(content, policy, "ownership")
    if ownership.get("cleanse_factor") is not None:
        return max(0.0, min(1.0, float(ownership["cleanse_factor"])))
    return float(base)


def _percent(value: float) -> str:
    return f"{float(value) * 100:.1f}%"


def _score_average(entry: dict[str, Any]) -> float | None:
    scores = entry.get("scores") or {}
    if not scores:
        return None
    return sum(float(value) for value in scores.values()) / len(scores)


def _prior_entry(team: Any, entity: str) -> tuple[int | None, dict[str, Any] | None]:
    for report in reversed(list(getattr(team, "audit_history", []) or [])):
        for entry in report.get("entities") or []:
            if entry.get("key") == entity and entry.get("checked"):
                return int(report.get("round")), entry
    return None, None


def run_audit(content: dict[str, Any], team: Any, round_number: int) -> dict[str, Any] | None:
    """Produce the deterministic recurring audit report at round close, if cadence is on."""
    if block(content) is None:
        return None
    policy = policy_for_team(content, team)
    cadence = (policy or {}).get("audit_cadence", "none")
    audit_field = fields(content).get("audit_cadence") or {}
    option = (audit_field.get("options") or {}).get(cadence) or {}
    coverage = option.get("coverage") or "none"
    if coverage == "none":
        return None
    entities_order = list(content["data"]["entities"])
    if coverage == "sample":
        sample = [entity for entity in (option.get("sample_entities") or []) if entity in entities_order]
        checked_set = set(sample)
    else:
        checked_set = set(entities_order)
    config = block(content).get("audit") or {}
    threshold = float(config.get("issue_threshold", 0.05))
    multipliers = config.get("dimension_multipliers") or {}
    dimension_labels = config.get("dimension_labels") or {}
    remediation = config.get("remediation") or {}
    display_entities = content["display"]["entities"]
    first_text = str(config.get("first_audit_text") or "First audit")
    no_change_text = str(config.get("no_change_text") or "No change")
    entries: list[dict[str, Any]] = []
    issues_count = 0
    checked_errors: list[float] = []
    for entity in entities_order:
        name = display_entities[entity]["name"]
        if entity not in checked_set:
            entries.append({
                "key": entity, "name": name, "checked": False, "status": "unchecked",
                "status_text": "Not checked in this sample", "error_rate": None, "error_text": None,
                "scores": {}, "score_texts": {}, "issue": False, "issues_text": "",
                "remediation": "", "change_text": "",
            })
            continue
        error = float(team.err[entity])
        checked_errors.append(error)
        scores = {
            dimension: max(0.0, min(1.0, 1.0 - error * float(multipliers.get(dimension, 1.0))))
            for dimension in ("completeness", "accuracy", "uniqueness")
        }
        issue = error > threshold
        if issue:
            issues_count += 1
        prior_round, prior = _prior_entry(team, entity)
        change_text = first_text
        if prior is not None:
            current_avg = sum(scores.values()) / len(scores)
            prior_avg = _score_average(prior)
            if prior_avg is None:
                change_text = f"{first_text} (round {prior_round})" if prior_round else first_text
            else:
                delta = current_avg - prior_avg
                if delta >= 0.0005:
                    change_text = f"Improved {delta * 100:.1f} points vs round {prior_round}"
                elif delta <= -0.0005:
                    change_text = f"Worse {abs(delta) * 100:.1f} points vs round {prior_round}"
                else:
                    change_text = f"{no_change_text} vs round {prior_round}"
        entries.append({
            "key": entity,
            "name": name,
            "checked": True,
            "status": "issue" if issue else "ok",
            "status_text": "Needs attention" if issue else "No material issue",
            "error_rate": round(error, 6),
            "error_text": _percent(error),
            "scores": {key: round(value, 6) for key, value in scores.items()},
            "score_texts": {key: _percent(value) for key, value in scores.items()},
            "dims": [
                {"key": key, "label": dimension_labels.get(key) or key.title(), "text": _percent(scores[key])}
                for key in ("completeness", "accuracy", "uniqueness")
            ],
            "issue": issue,
            "issues_text": display_entities[entity].get("symptom", "") if issue else "",
            "remediation": str(remediation.get(entity) or "") if issue else "",
            "change_text": change_text,
        })
    checked_count = len(checked_errors)
    avg_error = sum(checked_errors) / checked_count if checked_count else 0.0
    if coverage == "sample":
        confidence = float(option.get("confidence", 0.8))
        sample_note = (
            f"Sample audit: {checked_count} of {len(entities_order)} data areas checked "
            f"at {round(confidence * 100)}% confidence. Areas outside the sample are not reported this round."
        )
    else:
        confidence = float(option.get("confidence", 1.0))
        sample_note = f"Full audit: all {len(entities_order)} data areas checked."
    summary = (
        f"{issues_count} of {checked_count} checked data areas need attention; "
        f"average error rate {float(avg_error) * 100:.1f}%."
    )
    return {
        "round": round_number,
        "cadence": cadence,
        "label": str(option.get("label") or cadence),
        "coverage": coverage,
        "coverage_label": f"{checked_count} of {len(entities_order)} data areas",
        "confidence": round(confidence, 4),
        "sample_note": sample_note,
        "summary": summary,
        "issues_count": issues_count,
        "checked_count": checked_count,
        "average_error": round(avg_error, 6),
        "average_error_text": _percent(avg_error),
        "entities": entries,
        "comparison_round": next(
            (int(report["round"]) for report in reversed(list(getattr(team, "audit_history", []) or []))),
            None,
        ),
    }


def _live_or_planned(content: dict[str, Any], team: Any, round_number: int, keys: Iterable[str]) -> tuple[list[str], list[str], list[str]]:
    live: list[str] = []
    planned: list[str] = []
    absent: list[str] = []
    options = content.get("options") or {}
    for key in keys:
        name = str((options.get(key) or {}).get("name") or key)
        golive = team.golive.get(key)
        if golive is not None and golive <= round_number:
            live.append(name)
        elif golive is not None:
            planned.append(name)
        else:
            absent.append(name)
    return live, planned, absent


def file_silo_diagnostics(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    policy: dict[str, str] | None,
) -> list[dict[str, Any]]:
    """Derive the five textbook file-environment problems from real estate and policy state."""
    if block(content) is None:
        return []
    config = block(content).get("file_silo") or {}
    items = config.get("items") or {}
    labels = config.get("status_labels") or {}
    data_entities = list(content["data"]["entities"])
    avg_error = sum(float(team.err[entity]) for entity in data_entities) / len(data_entities) if data_entities else 0.0
    policy = policy or defaults(content)
    access_label = str(_option(content, policy, "access").get("label") or "Open access")
    security_level = max(
        [int((buy or {}).get("addons", {}).get("security", 0) or 0) for buy in (getattr(team, "buy", {}) or {}).values()]
        or [0]
    )

    data_keys = ("warehouse", "lake", "nosql_store", "sql_server", "oracle_db", "mysql", "hadoop_platform", "data_mart")
    foundation_keys = ("integration", "mdm") + data_keys
    sharing_keys = ("integration", "mdm", "collab", "knowledge", "warehouse", "lake", "supplier_exchange")
    stores_live, stores_planned, _ = _live_or_planned(content, team, round_number, data_keys)
    data_live, data_planned, _ = _live_or_planned(content, team, round_number, foundation_keys)
    sharing_live, sharing_planned, _ = _live_or_planned(content, team, round_number, sharing_keys)
    mdm_live = team.golive.get("mdm", 99) <= round_number
    mdm_planned = team.golive.get("mdm") is not None and not mdm_live
    integration_live = team.golive.get("integration", 99) <= round_number
    integration_owned = team.golive.get("integration") is not None
    any_data_owned = any(team.golive.get(key) is not None for key in foundation_keys)
    any_store_owned = any(team.golive.get(key) is not None for key in data_keys)
    any_sharing_owned = any(team.golive.get(key) is not None for key in sharing_keys)

    def status_label(status: str) -> str:
        return str(labels.get(status) or status.title())

    def evidence(spec: dict[str, Any], family: str, mapping: dict[str, Any]) -> str:
        template = str(spec.get(f"evidence_{family}") or spec.get("evidence") or "")
        try:
            return template.format(**mapping)
        except (KeyError, IndexError, ValueError):
            return template

    out: list[dict[str, Any]] = []

    # 1) Data redundancy and inconsistency.
    if mdm_live and avg_error <= 0.05:
        redundancy_status = "resolved"
    elif mdm_live or mdm_planned or avg_error <= 0.10:
        redundancy_status = "reducing"
    else:
        redundancy_status = "open"
    family = "live" if mdm_live else "planned" if mdm_planned else "none"
    spec = items.get("data_redundancy") or {}
    out.append({
        "key": "data_redundancy", "label": spec.get("label") or "Data redundancy and inconsistency",
        "status": redundancy_status, "status_text": status_label(redundancy_status),
        "evidence": evidence(spec, family, {"avg_error": f"{avg_error * 100:.1f}"}),
        "fix": spec.get("fix") or "",
    })

    # 2) Program-data dependence.
    if integration_live and mdm_live and any(store_live for store_live in [
        team.golive.get(key, 99) <= round_number for key in data_keys
    ]):
        dependence_status = "resolved"
    elif any_data_owned or integration_owned:
        dependence_status = "reducing"
    else:
        dependence_status = "open"
    family = "live" if data_live else "planned" if data_planned else "none"
    spec = items.get("program_data_dependence") or {}
    out.append({
        "key": "program_data_dependence",
        "label": spec.get("label") or "Program-data dependence",
        "status": dependence_status, "status_text": status_label(dependence_status),
        "evidence": evidence(spec, family, {
            "live_services": ", ".join(data_live) if data_live else "none",
            "planned_services": ", ".join(data_planned) if data_planned else "none",
        }),
        "fix": spec.get("fix") or "",
    })

    # 3) Inflexibility.
    if any(team.golive.get(key, 99) <= round_number for key in data_keys):
        inflex_status = "resolved"
    elif any_store_owned:
        inflex_status = "reducing"
    else:
        inflex_status = "open"
    family = "live" if stores_live else "planned" if stores_planned else "none"
    spec = items.get("inflexibility") or {}
    out.append({
        "key": "inflexibility", "label": spec.get("label") or "Inflexibility",
        "status": inflex_status, "status_text": status_label(inflex_status),
        "evidence": evidence(spec, family, {
            "stores": ", ".join(stores_live) if stores_live else "none",
            "planned_stores": ", ".join(stores_planned) if stores_planned else "none",
        }),
        "fix": spec.get("fix") or "",
    })

    # 4) Poor security and privacy control.
    access_key = str(policy.get("access") or "open")
    if access_key == "least_privilege" or (access_key == "role_based" and security_level >= 50):
        security_status = "resolved"
    elif access_key in {"role_based", "least_privilege"} or security_level > 0:
        security_status = "reducing"
    else:
        security_status = "open"
    spec = items.get("poor_security") or {}
    out.append({
        "key": "poor_security", "label": spec.get("label") or "Poor security and privacy control",
        "status": security_status, "status_text": status_label(security_status),
        "evidence": evidence(spec, "default", {"access": access_label, "security_level": str(security_level)}),
        "fix": spec.get("fix") or "",
    })

    # 5) No sharing across units.
    if integration_live and (mdm_live or any(team.golive.get(key, 99) <= round_number for key in sharing_keys if key not in {"integration"})):
        sharing_status = "resolved"
    elif any_sharing_owned:
        sharing_status = "reducing"
    else:
        sharing_status = "open"
    family = "live" if sharing_live else "planned" if sharing_planned else "none"
    spec = items.get("no_sharing") or {}
    out.append({
        "key": "no_sharing", "label": spec.get("label") or "No sharing across units",
        "status": sharing_status, "status_text": status_label(sharing_status),
        "evidence": evidence(spec, family, {
            "services": ", ".join(sharing_live) if sharing_live else "none",
            "planned_services": ", ".join(sharing_planned) if sharing_planned else "none",
        }),
        "fix": spec.get("fix") or "",
    })
    return out


def build_view(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    *,
    pending: dict[str, str] | None = None,
    estate_team: Any | None = None,
) -> dict[str, Any] | None:
    """Student-facing governance payload for the Data hub; None on 0.7.0 packs."""
    raw = block(content)
    if raw is None:
        return None
    current = policy_for_team(content, team) or defaults(content)
    selected = dict(pending) if pending is not None else dict(current)
    field_rows = []
    for key, spec in fields(content).items():
        options = []
        for option_key, option in (spec.get("options") or {}).items():
            requires = list(option.get("requires") or [])
            requires_names = [
                str((content.get("options") or {}).get(req, {}).get("name") or req) for req in requires
            ]
            cost = float(option.get("cost") or 0.0)
            cost_value = round(cost * 1_000_000)
            options.append({
                "key": option_key,
                "label": option.get("label") or option_key,
                "description": option.get("description") or "",
                "cost": cost,
                "cost_text": f"${cost_value:,} per round" if cost_value else "No extra cost",
                "requires": requires,
                "requires_text": f"Needs {' and '.join(requires_names)} live" if requires_names else "",
                "available": all(
                    (estate_team or team).golive.get(req, 99) <= round_number for req in requires
                ),
            })
        field_rows.append({
            "key": key,
            "label": spec.get("label") or key,
            "help": spec.get("help") or "",
            "options": options,
            "current": current.get(key, defaults(content).get(key)),
            "saved": current.get(key, defaults(content).get(key)),
            "selected": selected.get(key, current.get(key)),
        })
    audit_config = raw.get("audit") or {}
    history = list(getattr(team, "audit_history", []) or [])
    latest_audit = copy.deepcopy(history[-1]) if history else None
    selected_cost = policy_cost(content, selected)
    current_cost = policy_cost(content, current)
    cost_value = round(selected_cost * 1_000_000)
    current_value = round(current_cost * 1_000_000)
    return {
        "intro": raw.get("intro") or "",
        "fields": field_rows,
        "defaults": defaults(content),
        "current": current,
        "selected": selected,
        "cost_per_round": selected_cost,
        "cost_per_round_text": f"${cost_value:,} per round" if cost_value else "No additional cost",
        "current_cost_text": f"${current_value:,} per round" if current_value else "No additional cost",
        "audit_report": latest_audit,
        "audit_report_count": len(history),
        "no_report_text": audit_config.get("no_report_text") or "",
        "file_silo_heading": (raw.get("file_silo") or {}).get("heading") or "File-environment problems",
        "file_silo_intro": (raw.get("file_silo") or {}).get("intro") or "",
        "file_silo": file_silo_diagnostics(content, estate_team or team, round_number, selected),
    }
