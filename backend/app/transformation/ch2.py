"""Laudon chapter 2: TPS/MIS/KMS system roles, derived DSS/ESS and Power BI/Tableau.

Pack 0.8.0 authors a role list on every option and derives DSS and ESS from real
configuration (live data foundation, integration/master data, analytics, AI decision
feature, executive presentation/portal, security and executive support). Packs without
a ``system_types`` block are untouched: no role tags, no derived capability and exact
0.7.0 / neutral 0.8.0 parity.
"""

from __future__ import annotations

from typing import Any

from app.api.words import humanize


def block(content: dict[str, Any]) -> dict[str, Any] | None:
    raw = content.get("system_types")
    return raw if isinstance(raw, dict) else None


def role_defs(content: dict[str, Any]) -> dict[str, Any]:
    return dict((block(content) or {}).get("roles") or {})


def role_labels(content: dict[str, Any]) -> dict[str, str]:
    return {key: str(row.get("label") or key.upper()) for key, row in role_defs(content).items()}


def option_roles(content: dict[str, Any], option_key: str) -> list[str]:
    option = (content.get("options") or {}).get(option_key) or {}
    return [str(role) for role in (option.get("system_roles") or []) if isinstance(role, str)]


def _live_keys(content: dict[str, Any], team: Any, round_number: int) -> list[str]:
    return [key for key in (content.get("options") or {}) if (getattr(team, "golive", {}) or {}).get(key, 99) <= round_number]


def _addon_level(team: Any, live_keys: list[str], addon_key: str) -> int:
    best = 0
    for key in live_keys:
        buy = (getattr(team, "buy", {}) or {}).get(key) or {}
        addons = buy.get("addons") or {}
        try:
            level = int(addons.get(addon_key) or 0)
        except (TypeError, ValueError):
            level = 0
        best = max(best, max(0, min(100, level)))
    return best


def _sponsor_level(team: Any, live_keys: list[str]) -> int:
    best = 0
    for key in live_keys:
        buy = (getattr(team, "buy", {}) or {}).get(key) or {}
        try:
            level = int(buy.get("rollout_sponsor") or 0)
        except (TypeError, ValueError):
            level = 0
        best = max(best, max(0, min(100, level)))
    return best


def _names(content: dict[str, Any], keys: list[str]) -> list[str]:
    options = content.get("options") or {}
    return [str(options[key]["name"]) for key in keys if key in options]


def _unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if value))


def _prereq_row(spec: dict[str, Any], passed: bool, actual: str) -> dict[str, Any]:
    return {
        "key": str(spec.get("key") or ""),
        "label": str(spec.get("label") or ""),
        "detail": str(spec.get("detail") or ""),
        "passed": bool(passed),
        "actual_text": actual,
    }


def role_state(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    E: dict[str, float],
) -> dict[str, Any] | None:
    """Deterministically derive TPS/MIS/KMS status and DSS/ESS prerequisites."""
    raw = block(content)
    if raw is None:
        return None
    defs = role_defs(content)
    live = _live_keys(content, team, round_number)

    def sources_for(role: str) -> list[str]:
        return _names(content, [key for key in live if role in option_roles(content, key)])

    tps_sources = sources_for("tps")
    tps_active = bool(tps_sources)
    mis_sources = sources_for("mis")
    mis_caps = [
        cap for cap in ("reporting_olap", "visual_analytics")
        if float(E.get(cap, 0.0) or 0.0) >= float((raw.get("dss") or {}).get("pass_level", 0.05))
    ]
    mis_active = bool(mis_sources)
    kms_sources = sources_for("kms")
    kms_active = bool(kms_sources)

    # --- DSS: data foundation + integration/master data + analytics + AI decision feature.
    dss_cfg = raw.get("dss") or {}
    dss_pass = float(dss_cfg.get("pass_level", 0.05))
    data_sources = _names(content, [key for key in live if key in (dss_cfg.get("data_foundation") or [])])
    integration_sources = _names(content, [key for key in live if key in (dss_cfg.get("integration_foundation") or [])])
    analytics_caps = [
        cap for cap in (dss_cfg.get("analytics_caps") or [])
        if float(E.get(cap, 0.0) or 0.0) >= dss_pass
    ]
    analytics_option_sources = _names(content, [key for key in live if key in (dss_cfg.get("analytics_options") or [])])
    ai_addon = dss_cfg.get("ai_addon") or {}
    ai_addon_level = _addon_level(team, live, str(ai_addon.get("key") or "analytics"))
    ai_threshold = int(ai_addon.get("threshold", 50))
    ai_caps = set(dss_cfg.get("ai_decision_caps") or [])
    ai_options = set(dss_cfg.get("ai_decision_options") or [])
    ai_sources = _names(content, [
        key for key in live
        if key in ai_options or bool(ai_caps & set(((content.get("options") or {}).get(key) or {}).get("caps") or {}))
    ])
    ai_addon_ok = ai_addon_level >= ai_threshold
    ai_ok = ai_addon_ok or bool(ai_sources)
    analytics_parts = _unique([humanize(cap) for cap in analytics_caps] + analytics_option_sources)
    analytics_ok = bool(analytics_caps) or bool(analytics_option_sources)
    if ai_addon_level:
        ai_actual = f"Analytics and AI add-on {ai_addon_level}%" + ("" if ai_addon_ok else f" (needs {ai_threshold}%)")
        if ai_sources:
            ai_actual += " · " + ", ".join(ai_sources)
    elif ai_sources:
        ai_actual = ", ".join(ai_sources)
    else:
        ai_actual = f"Add-on 0% (needs {ai_threshold}%) · no decision feature live"
    dss_outcomes = {
        "data_foundation": (bool(data_sources), ", ".join(data_sources) or "none live"),
        "integration_foundation": (bool(integration_sources), ", ".join(integration_sources) or "none live"),
        "analytics": (analytics_ok, ", ".join(analytics_parts) or "none live"),
        "ai": (ai_ok, ai_actual),
    }
    dss_prereqs = []
    for spec in dss_cfg.get("prerequisites") or []:
        passed, actual = dss_outcomes.get(str(spec.get("key") or ""), (False, "not checked"))
        dss_prereqs.append(_prereq_row(spec, passed, actual))
    dss_enabled = bool(dss_prereqs) and all(row["passed"] for row in dss_prereqs)
    dss_derived = dss_cfg.get("derived_cap") or {}

    # --- ESS: MIS/DSS foundation + executive presentation + portal + security + support.
    ess_cfg = raw.get("ess") or {}
    foundation_ok = dss_enabled or bool(mis_sources) or bool(mis_caps)
    if dss_enabled:
        foundation_actual = "DSS enabled"
    elif mis_sources or mis_caps:
        foundation_actual = "MIS active: " + (", ".join(_unique(mis_sources + [humanize(cap) for cap in mis_caps])) or "reporting live")
    else:
        foundation_actual = "no DSS or MIS foundation"
    executive_option = str(ess_cfg.get("executive_option") or "executive_cockpit")
    presentation_keys = [key for key in live if key in (ess_cfg.get("presentation_options") or [])]
    presentation_sources = _names(content, presentation_keys)
    portal_addon = ess_cfg.get("portal_addon") or {}
    portal_level = _addon_level(team, live, str(portal_addon.get("key") or "mobile_portal"))
    portal_threshold = int(portal_addon.get("threshold", 50))
    executive_live = executive_option in live
    portal_ok = portal_level >= portal_threshold or executive_live
    if executive_live:
        portal_actual = f"{_names(content, [executive_option])[0]} live"
    else:
        portal_actual = f"Mobile and portal add-on {portal_level}%" + ("" if portal_level >= portal_threshold else f" (needs {portal_threshold}%)")
    security_addon = ess_cfg.get("security_addon") or {}
    security_level = _addon_level(team, live, str(security_addon.get("key") or "security"))
    security_threshold = int(security_addon.get("threshold", 50))
    security_ok = security_level >= security_threshold
    security_actual = f"Security add-on {security_level}%" + ("" if security_ok else f" (needs {security_threshold}%)")
    sponsor_level = _sponsor_level(team, live)
    sponsor_threshold = int(ess_cfg.get("sponsor_threshold", 50))
    support_ok = executive_live or sponsor_level >= sponsor_threshold
    if executive_live:
        support_actual = f"{_names(content, [executive_option])[0]} live"
    else:
        support_actual = f"Senior sponsorship {sponsor_level}%" + ("" if sponsor_level >= sponsor_threshold else f" (needs {sponsor_threshold}%)")
    ess_outcomes = {
        "foundation": (foundation_ok, foundation_actual),
        "presentation": (bool(presentation_sources), ", ".join(presentation_sources) or "none live"),
        "portal": (portal_ok, portal_actual),
        "security": (security_ok, security_actual),
        "support": (support_ok, support_actual),
    }
    ess_prereqs = []
    for spec in ess_cfg.get("prerequisites") or []:
        passed, actual = ess_outcomes.get(str(spec.get("key") or ""), (False, "not checked"))
        ess_prereqs.append(_prereq_row(spec, passed, actual))
    ess_enabled = bool(ess_prereqs) and all(row["passed"] for row in ess_prereqs)
    ess_derived = ess_cfg.get("derived_cap") or {}

    def role_row(key: str, *, active: bool, status: str, sources: list[str],
                 prerequisites: list[dict[str, Any]] | None = None, note: str = "",
                 derived_level: float = 0.0) -> dict[str, Any]:
        cfg = defs.get(key) or {}
        return {
            "key": key,
            "label": str(cfg.get("label") or key.upper()),
            "name": str(cfg.get("name") or key.upper()),
            "description": str(cfg.get("description") or ""),
            "effect": str(cfg.get("effect") or ""),
            "active": bool(active),
            "status_text": status,
            "sources": sources,
            "sources_text": ", ".join(sources) or "none",
            "prerequisites": prerequisites or [],
            "failed": [row["label"] for row in (prerequisites or []) if not row["passed"]],
            "note": note,
            "derived_cap_level": derived_level,
        }

    roles = [
        role_row("tps", active=tps_active, status="Active" if tps_active else "Not active", sources=tps_sources),
        role_row("mis", active=mis_active, status="Active" if mis_active else "Not active",
                 sources=_unique(mis_sources + [humanize(cap) for cap in mis_caps])),
        role_row("dss", active=dss_enabled, status="Enabled" if dss_enabled else "Locked",
                 sources=_unique(data_sources + integration_sources + analytics_parts + ai_sources),
                 prerequisites=dss_prereqs,
                 note=str(dss_cfg.get("active_text") if dss_enabled else dss_cfg.get("locked_text") or ""),
                 derived_level=float(dss_derived.get("level") or 0.0) if dss_enabled else 0.0),
        role_row("ess", active=ess_enabled, status="Enabled" if ess_enabled else "Locked",
                 sources=_unique(presentation_sources + ([_names(content, [executive_option])[0]] if executive_live else [])),
                 prerequisites=ess_prereqs,
                 note=str(ess_cfg.get("active_text") if ess_enabled else ess_cfg.get("locked_text") or ""),
                 derived_level=float(ess_derived.get("level") or 0.0) if ess_enabled else 0.0),
        role_row("kms", active=kms_active, status="Active" if kms_active else "Not active", sources=kms_sources),
    ]
    derived_caps: dict[str, float] = {}
    if dss_enabled and dss_derived.get("key"):
        derived_caps[str(dss_derived["key"])] = max(0.0, min(1.0, float(dss_derived.get("level") or 0.0)))
    if ess_enabled and ess_derived.get("key"):
        derived_caps[str(ess_derived["key"])] = max(0.0, min(1.0, float(ess_derived.get("level") or 0.0)))
    return {
        "intro": str(raw.get("intro") or ""),
        "roles": roles,
        "dss_enabled": dss_enabled,
        "ess_enabled": ess_enabled,
        "derived_caps": derived_caps,
        "role_tag_text": dict(raw.get("role_tag_text") or {}),
    }


def apply_derived_caps(content: dict[str, Any], team: Any, round_number: int, E: dict[str, float]) -> dict[str, Any] | None:
    """Add bounded derived DSS/ESS capability levels when the prerequisites are met."""
    state = role_state(content, team, round_number, E)
    if state is None:
        return None
    for cap, level in (state.get("derived_caps") or {}).items():
        if level > 0:
            E[cap] = min(1.0, max(float(E.get(cap, 0.0) or 0.0), float(level)))
    return state


def _dss_applicable(content: dict[str, Any], option_key: str) -> bool:
    cfg = (block(content) or {}).get("dss") or {}
    option = (content.get("options") or {}).get(option_key) or {}
    caps = set((option.get("caps") or {}).keys())
    return bool(
        "dss" in option_roles(content, option_key)
        or option_key in (cfg.get("analytics_options") or [])
        or caps & (set(cfg.get("analytics_caps") or []) | set(cfg.get("ai_decision_caps") or []))
    )


def _ess_applicable(content: dict[str, Any], option_key: str) -> bool:
    cfg = (block(content) or {}).get("ess") or {}
    return bool(
        "ess" in option_roles(content, option_key)
        or option_key in (cfg.get("presentation_options") or [])
        or option_key == cfg.get("executive_option")
    )


def option_role_tags(
    content: dict[str, Any],
    option_key: str,
    state: dict[str, Any] | None,
    *,
    include_derived: bool = True,
) -> list[str]:
    """Static system-role labels plus derived DSS-enabled/ESS-enabled chips."""
    raw = block(content)
    if raw is None:
        return []
    labels = role_labels(content)
    tags = [labels[role] for role in option_roles(content, option_key) if role in labels]
    tag_text = raw.get("role_tag_text") or {}
    if state and include_derived:
        if state.get("dss_enabled") and _dss_applicable(content, option_key):
            tags.append(str(tag_text.get("dss_enabled") or "DSS-enabled"))
        if state.get("ess_enabled") and _ess_applicable(content, option_key):
            tags.append(str(tag_text.get("ess_enabled") or "ESS-enabled"))
    return _unique(tags)


def option_role_tooltip(content: dict[str, Any], option_key: str, state: dict[str, Any] | None) -> str:
    """Plain prerequisite/effect tooltip for role chips."""
    raw = block(content)
    if raw is None:
        return ""
    defs = role_defs(content)
    parts: list[str] = []
    for role in option_roles(content, option_key):
        cfg = defs.get(role) or {}
        if cfg:
            parts.append(f"{cfg.get('label')}: {cfg.get('description')} {cfg.get('effect')}".strip())
    tag_text = raw.get("role_tag_text") or {}
    if state:
        role_by_key = {row["key"]: row for row in state.get("roles") or []}
        if _dss_applicable(content, option_key):
            row = role_by_key.get("dss") or {}
            if state.get("dss_enabled"):
                parts.append(f"{tag_text.get('dss_enabled') or 'DSS-enabled'}: {row.get('note') or ''}".strip())
            else:
                missing = ", ".join(row.get("failed") or [])
                parts.append(f"DSS locked. Missing: {missing}" if missing else "DSS locked.")
        if _ess_applicable(content, option_key):
            row = role_by_key.get("ess") or {}
            if state.get("ess_enabled"):
                parts.append(f"{tag_text.get('ess_enabled') or 'ESS-enabled'}: {row.get('note') or ''}".strip())
            else:
                missing = ", ".join(row.get("failed") or [])
                parts.append(f"ESS locked. Missing: {missing}" if missing else "ESS locked.")
    return " | ".join(part for part in parts if part)
