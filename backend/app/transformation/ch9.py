"""Laudon chapter 9: Bullwhip Index, supply-chain signal sharing and CRM roles.

The Bullwhip Index is always measured in pack 0.8.0 (a supporting diagnostic, never in
the Balanced Scorecard firm score). Its causal effects only activate from an explicit
supply-chain demand-signal decision, so pack 0.8.0 with no Chapter 9 decisions keeps the
exact 0.7.0 calibration. Operational CRM is derived from the existing sales/service
capabilities; analytical CRM is derived from clean customer data, a live data store,
analytics and a customer-insight capability, and reuses existing capability weights
without double counting.
"""

from __future__ import annotations

from typing import Any, Iterable

from app.api.words import humanize


class Ch9Error(ValueError):
    """A supply-chain or Chapter 9 decision the pack rules refuse."""


def block(content: dict[str, Any]) -> dict[str, Any] | None:
    raw = content.get("bullwhip")
    return raw if isinstance(raw, dict) and raw.get("enabled") is not False else None


def crm_block(content: dict[str, Any]) -> dict[str, Any] | None:
    raw = content.get("crm")
    return raw if isinstance(raw, dict) else None


def options(content: dict[str, Any]) -> dict[str, Any]:
    return dict(((block(content) or {}).get("policy") or {}).get("options") or {})


def default_key(content: dict[str, Any]) -> str:
    policy = (block(content) or {}).get("policy") or {}
    defaults = policy.get("default") or "none"
    return defaults if defaults in options(content) else "none"


def validate_policy(content: dict[str, Any], policy: Any) -> str:
    if block(content) is None:
        raise Ch9Error("this case does not use supply-chain demand signals")
    if not isinstance(policy, dict):
        raise Ch9Error("the supply-chain demand-signal choice must be a setting")
    unknown = set(policy) - {"signal_sharing"}
    if unknown:
        raise Ch9Error("the supply-chain demand-signal choice contains an unknown field")
    key = policy.get("signal_sharing")
    if key not in options(content):
        raise Ch9Error("choose a valid option for Supply-chain demand signals")
    return str(key)


def policy_for_team(content: dict[str, Any], team: Any) -> str:
    key = getattr(team, "supply_chain_policy", None)
    return str(key) if key in options(content) else default_key(content)


def pending_policy(content: dict[str, Any], commands: Iterable[dict[str, Any]]) -> str | None:
    if block(content) is None:
        return None
    found: str | None = None
    count = 0
    for command in commands or []:
        if command.get("op") != "model_supply_chain":
            continue
        count += 1
        try:
            found = validate_policy(content, {"signal_sharing": command.get("signal_sharing")})
        except Ch9Error:
            found = None
    return found if count == 1 else None


def policy_cost(content: dict[str, Any], key: str | None) -> float:
    if not key or block(content) is None:
        return 0.0
    option = options(content).get(key) or {}
    return float(option.get("cost") or 0.0)


def prereq_problem(content: dict[str, Any], team: Any, round_number: int, key: str) -> str | None:
    option = options(content).get(key)
    if not isinstance(option, dict):
        return "choose a valid option for Supply-chain demand signals"
    live = {name for name, go_live in (getattr(team, "golive", {}) or {}).items() if go_live <= round_number}
    req_any = list(option.get("requires_any_live") or [])
    req_all = list(option.get("requires_all_live") or [])
    missing_any = bool(req_any) and not any(name in live for name in req_any)
    missing_all = any(name not in live for name in req_all)
    if missing_any or missing_all:
        return str(option.get("requires_text") or "the required supplier systems are not live yet")
    return None


def apply_policy(content: dict[str, Any], team: Any, round_number: int, policy: Any) -> str:
    key = validate_policy(content, policy)
    problem = prereq_problem(content, team, round_number, key)
    if problem:
        raise Ch9Error(problem)
    team.supply_chain_policy = key
    return key


def capability_bonus(content: dict[str, Any], team: Any, round_number: int) -> dict[str, float]:
    """Small capability lift from an active signal-sharing policy (neutral when default)."""
    if block(content) is None:
        return {}
    key = policy_for_team(content, team)
    if key == default_key(content):
        return {}
    if prereq_problem(content, team, round_number, key):
        return {}
    option = options(content).get(key) or {}
    out: dict[str, float] = {}
    for field, cap in (("visibility_bonus", "visibility"),
                       ("supplier_collaboration_bonus", "supplier_collaboration")):
        value = float(option.get(field) or 0.0)
        if value > 0:
            out[cap] = value
    return out


def effect_state(content: dict[str, Any], team: Any, key: str | None = None) -> dict[str, Any]:
    block_raw = block(content)
    if block_raw is None:
        return {}
    key = key or policy_for_team(content, team)
    option = options(content).get(key) or {}
    effects = block_raw.get("effects") or {}
    threshold = float(effects.get("threshold", 1.05))
    scale = float(effects.get("scale", 1.5))
    prior = float(getattr(team, "bullwhip_prev", block_raw.get("baseline", 1.0)) or block_raw.get("baseline", 1.0))
    enabled = bool(option.get("effects_enabled"))
    intensity = 0.0
    if enabled and scale > 0 and prior > threshold:
        intensity = min(1.0, max(0.0, (prior - threshold) / scale))
    buffer_cap = float(effects.get("buffer_cap", 0.15))
    buffer_share = min(buffer_cap, float(effects.get("buffer_share", 0.08)) * intensity)
    return {
        "policy": key,
        "policy_label": str(option.get("label") or key),
        "effects_enabled": enabled,
        "prior": prior,
        "threshold": threshold,
        "scale": scale,
        "intensity": intensity,
        "supplier_stability_penalty": float(effects.get("supplier_stability_penalty", 0.25)) * intensity,
        "forecast_penalty": float(effects.get("forecast_penalty", 0.20)) * intensity,
        "buffer_share": buffer_share,
        "buffer_cap": buffer_cap,
    }


def effect_text(content: dict[str, Any], state: dict[str, Any]) -> str:
    raw = block(content) or {}
    texts = raw.get("texts") or {}
    if not state.get("effects_enabled"):
        return str(texts.get("no_effect_note") or "")
    if state.get("intensity", 0.0) > 0:
        template = str(texts.get("effect_note") or "")
        try:
            return template.format(
                prior=f"{state['prior']:.2f}", threshold=f"{state['threshold']:.2f}",
                forecast=f"{state['forecast_penalty'] * 100:.0f}%",
                supplier=f"{state['supplier_stability_penalty']:.2f}",
                buffer=f"{state['buffer_share'] * 100:.0f}%",
            )
        except (KeyError, IndexError, ValueError):
            return template
    template = str(texts.get("ok_note") or "")
    try:
        return template.format(prior=f"{state['prior']:.2f}", threshold=f"{state['threshold']:.2f}")
    except (KeyError, IndexError, ValueError):
        return template


def _pvariance(values: list[float]) -> float:
    if not values:
        return 0.0
    mean = sum(values) / len(values)
    return sum((value - mean) ** 2 for value in values) / len(values)


def dampening(
    content: dict[str, Any],
    m: dict[str, Any],
    E: dict[str, float],
    policy_key: str,
) -> dict[str, Any]:
    raw = block(content) or {}
    weights = raw.get("damp_weights") or {}
    labels = raw.get("components") or {}
    option = options(content).get(policy_key) or {}
    values = {
        "supplier_collaboration": float(E.get("supplier_collaboration", 0.0) or 0.0),
        "supplier_visibility": float(E.get("supplier_visibility", 0.0) or 0.0),
        "edi_customer": float(E.get("edi_customer", 0.0) or 0.0),
        "demand_forecasting": float(E.get("demand_forecasting", 0.0) or 0.0),
        "forecast_accuracy": float(m.get("K17_fc_acc", 0.0) or 0.0),
    }
    bonus = float(option.get("damp_bonus") or 0.0)
    channel_signal = (values["supplier_collaboration"] + values["supplier_visibility"]
                      + values["edi_customer"] + bonus)
    components = []
    total = 0.0
    for key, weight in weights.items():
        weight_value = float(weight)
        value = values.get(key, 0.0)
        contribution = weight_value * value
        if key == "forecast_accuracy" and channel_signal <= 1e-12:
            # Forecast accuracy only dampens when suppliers actually share a demand signal.
            contribution = 0.0
        total += contribution
        components.append({
            "key": key,
            "label": str(labels.get(key) or key.replace("_", " ").title()),
            "value": round(value, 4),
            "value_text": f"{value * 100:.0f}%" if key == "forecast_accuracy" else f"{value:.2f}",
            "weight_text": f"{weight_value * 100:.0f}%",
            "contribution": round(contribution, 4),
            "contribution_text": (f"{contribution * 100:.1f}%"
                                  if channel_signal > 1e-12 or key != "forecast_accuracy"
                                  else "needs a shared channel"),
        })
    if bonus:
        total += bonus
        components.append({
            "key": "policy",
            "label": str(labels.get("policy") or "Signal-sharing policy"),
            "value": bonus,
            "value_text": f"+{bonus * 100:.0f}%",
            "weight_text": "Policy",
            "contribution": round(bonus, 4),
            "contribution_text": f"+{bonus * 100:.0f}%",
        })
    cap = float(raw.get("damp_cap", 0.8))
    clamped = max(0.0, min(cap, total))
    return {"damp": clamped, "damp_text": f"{clamped * 100:.0f}%", "uncapped": total, "capped": total > cap, "components": components}


def compute_current(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    m: dict[str, Any],
    E: dict[str, float],
    effects_used: dict[str, Any] | None,
    policy_key: str,
) -> dict[str, Any]:
    """Compute the settled Bullwhip Index at round close from full-precision history."""
    raw = block(content) or {}
    option = options(content).get(policy_key) or {}
    demand_hist = list(getattr(team, "demand_history", []) or [])
    order_hist = list(getattr(team, "order_history", []) or [])
    demand_var = _pvariance(demand_hist)
    order_var = _pvariance(order_hist)
    raw_cap = float(raw.get("raw_cap", 10.0))
    if demand_var <= 1e-12:
        raw_ratio = 1.0 if order_var <= 1e-12 else raw_cap
    else:
        raw_ratio = max(0.0, min(raw_cap, order_var / demand_var))
    damp_info = dampening(content, m, E, policy_key)
    damp = damp_info["damp"]
    baseline = float(raw.get("baseline", 1.0))
    value = baseline if round_number <= 1 else max(0.0, 1.0 + (raw_ratio - 1.0) * (1.0 - damp))
    labels = raw.get("components") or {}
    components = [
        {
            "key": "raw", "label": str(labels.get("raw") or "Order vs demand swing"),
            "value_text": f"{raw_ratio:.2f}",
            "detail_text": f"order variance {order_var:.1f} / demand variance {demand_var:.1f}",
        },
        {
            "key": "damp", "label": str(labels.get("damp") or "Signal sharing dampening"),
            "value_text": damp_info["damp_text"],
            "detail_text": f"{(1.0 - damp) * 100:.0f}% of the swing passes through",
        },
    ]
    for component in damp_info["components"]:
        components.append({
            "key": component["key"], "label": component["label"],
            "value_text": component["value_text"],
            "detail_text": f"{component['weight_text']} weight -> {component['contribution_text']}",
        })
    texts = raw.get("texts") or {}
    policy_label = str(option.get("label") or policy_key)
    if round_number <= 1:
        explanation = str(texts.get("baseline_note") or "Round 1 is the baseline.")
    elif effects_used and effects_used.get("effects_enabled"):
        explanation = effect_text(content, effects_used)
    else:
        explanation = str(texts.get("no_effect_note") or "")
    effect_output = {
        "policy": policy_key,
        "policy_label": policy_label,
        "effects_enabled": bool((effects_used or {}).get("effects_enabled")),
        "prior": float((effects_used or {}).get("prior", baseline)),
        "intensity": float((effects_used or {}).get("intensity", 0.0)),
        "supplier_stability_penalty": float((effects_used or {}).get("supplier_stability_penalty", 0.0)),
        "forecast_penalty": float((effects_used or {}).get("forecast_penalty", 0.0)),
        "buffer_share": float((effects_used or {}).get("buffer_share", 0.0)),
    }
    return {
        "value": round(value, 6),
        "value_text": f"{value:.2f}",
        "round": round_number,
        "is_baseline": round_number <= 1,
        "baseline": baseline,
        "raw": round(raw_ratio, 6),
        "raw_text": f"{raw_ratio:.2f}",
        "demand_variance": round(demand_var, 6),
        "order_variance": round(order_var, 6),
        "damp": round(damp, 6),
        "damp_text": damp_info["damp_text"],
        "components": components,
        "damp_components": damp_info["components"],
        "policy": policy_key,
        "policy_label": policy_label,
        "effects_used": effect_output,
        "explanation": explanation,
        "threshold": float((effects_used or {}).get("threshold", (raw.get("effects") or {}).get("threshold", 1.05))),
    }


def analytical_ready(content: dict[str, Any], team: Any, round_number: int, E: dict[str, float]) -> bool:
    crm = crm_block(content)
    if crm is None:
        return True
    analytical = crm.get("analytical") or {}
    max_error = float(analytical.get("max_customer_error", 0.05))
    pass_level = float(analytical.get("pass_level", 0.05))
    clean = float((getattr(team, "err", {}) or {}).get("customer", 1.0)) <= max_error + 1e-12
    store_live = any((team.golive or {}).get(key, 99) <= round_number for key in (analytical.get("data_stores") or []))
    analytics_live = any(float(E.get(cap, 0.0)) >= pass_level for cap in (analytical.get("analytics_caps") or []))
    return bool(clean and store_live and analytics_live)


def crm_state(content: dict[str, Any], team: Any, round_number: int, E: dict[str, float]) -> dict[str, Any] | None:
    raw = crm_block(content)
    if raw is None:
        return None
    display = content.get("display") or {}
    options_map = content.get("options") or {}
    live_options = [key for key in options_map if (team.golive or {}).get(key, 99) <= round_number]
    operational_cfg = raw.get("operational") or {}
    operational_caps = operational_cfg.get("caps") or {}
    op_pass = float(operational_cfg.get("pass_level", 0.05))
    op_caps = []
    for key, label in operational_caps.items():
        level = float(E.get(key, 0.0) or 0.0)
        if level >= op_pass:
            op_caps.append({"key": key, "label": label, "level": round(level, 4), "level_text": f"{level * 100:.0f}%"})
    op_sources = []
    if op_caps:
        for option_key in live_options:
            caps = options_map[option_key].get("caps") or {}
            if any(cap in caps and float(E.get(cap, 0.0) or 0.0) > 0 for cap in operational_caps):
                op_sources.append(options_map[option_key]["name"])
    op_note = (str(operational_cfg.get("active_note") or "").format(sources=", ".join(op_sources) or "CRM applications")
               if op_caps else str(operational_cfg.get("inactive_note") or ""))
    operational = {
        "enabled": bool(op_caps), "label": str(operational_cfg.get("label") or "Operational CRM"),
        "status_text": "Active" if op_caps else "Not active",
        "capabilities": op_caps, "sources": op_sources, "sources_text": ", ".join(op_sources) or "none",
        "note": op_note, "effects": list(operational_cfg.get("effects") or []),
    }
    analytical_cfg = raw.get("analytical") or {}
    max_error = float(analytical_cfg.get("max_customer_error", 0.05))
    pass_level = float(analytical_cfg.get("pass_level", 0.05))
    err = float((team.err or {}).get("customer", 0.0))
    clean = err <= max_error + 1e-12
    stores = [key for key in (analytical_cfg.get("data_stores") or []) if (team.golive or {}).get(key, 99) <= round_number]
    store_names = [options_map[key]["name"] for key in stores if key in options_map]
    analytics_caps = [cap for cap in (analytical_cfg.get("analytics_caps") or []) if float(E.get(cap, 0.0)) >= pass_level]
    insight_caps = [cap for cap in (analytical_cfg.get("insight_caps") or []) if float(E.get(cap, 0.0)) >= pass_level]
    outcomes = {
        "customer_data": (clean, f"{err * 100:.1f}% customer error"),
        "data_store": (bool(stores), ", ".join(store_names) or "none live"),
        "analytics": (bool(analytics_caps), ", ".join(humanize(cap) for cap in analytics_caps) or "none live"),
        "insight": (bool(insight_caps), ", ".join(humanize(cap) for cap in insight_caps) or "none live"),
    }
    prerequisites = []
    for spec in analytical_cfg.get("prerequisites") or []:
        passed, actual = outcomes.get(spec.get("key"), (False, "not checked"))
        prerequisites.append({
            "key": spec.get("key"), "label": spec.get("label"), "detail": spec.get("detail"),
            "passed": bool(passed), "actual_text": actual,
        })
    enabled = bool(prerequisites) and all(row["passed"] for row in prerequisites)
    contributions = []
    if enabled:
        for kpi, rule in (content.get("kpis") or {}).get("rules", {}).items():
            for cap, weight in (rule.get("weights") or {}).items():
                if cap in (analytical_cfg.get("insight_caps") or []) and float(E.get(cap, 0.0)) > 0:
                    measure = (display.get("measures") or {}).get(kpi) or {}
                    contributions.append({
                        "kpi": kpi,
                        "kpi_label": str(measure.get("name") or humanize(kpi)),
                        "capability": cap,
                        "capability_label": humanize(cap),
                        "weight_text": f"{float(weight) * 100:.0f}%",
                        "level_text": f"{float(E.get(cap, 0.0)) * 100:.0f}%",
                    })
    insight_names = ", ".join(humanize(cap) for cap in insight_caps) or "customer insight"
    note = (str(analytical_cfg.get("active_note") or "").format(insights=insight_names)
            if enabled else str(analytical_cfg.get("locked_note") or ""))
    analytical = {
        "enabled": enabled, "label": str(analytical_cfg.get("label") or "Analytical CRM"),
        "status_text": "Enabled" if enabled else "Locked",
        "prerequisites": prerequisites,
        "failed": [row["label"] for row in prerequisites if not row["passed"]],
        "note": note,
        "contributions": contributions,
        "no_double_count_note": str(analytical_cfg.get("no_double_count_note") or ""),
    }
    return {
        "intro": str(raw.get("intro") or ""),
        "operational": operational,
        "analytical": analytical,
        "role_tags": dict(raw.get("role_tags") or {}),
    }


def build_view(
    content: dict[str, Any],
    team: Any,
    round_number: int,
    E: dict[str, float],
    *,
    pending: str | None = None,
) -> dict[str, Any] | None:
    raw = block(content)
    if raw is None:
        return None
    opts = options(content)
    current = policy_for_team(content, team)
    selected = pending if pending in opts else current
    rows = []
    for key, option in opts.items():
        cost = float(option.get("cost") or 0.0)
        cost_value = round(cost * 1_000_000)
        problem = prereq_problem(content, team, round_number, key)
        option_state = effect_state(content, team, key)
        rows.append({
            "key": key,
            "label": str(option.get("label") or key),
            "description": str(option.get("description") or ""),
            "cost": cost,
            "cost_text": f"${cost_value:,} per round" if cost_value else "No additional cost",
            "effects_enabled": bool(option.get("effects_enabled")),
            "available": problem is None,
            "requires_text": str(option.get("requires_text") or ""),
            "effect_preview": effect_text(content, option_state),
            "effect_active": bool(option_state.get("effects_enabled") and option_state.get("intensity", 0.0) > 0),
            "selected": key == selected,
            "current": key == current,
        })
    latest = None
    if getattr(team, "kpi_hist", None):
        latest = team.kpi_hist[-1].get("bullwhip")
    selected_option = opts.get(selected) or {}
    texts = raw.get("texts") or {}
    if latest is None:
        baseline = float(raw.get("baseline", 1.0))
        latest = {
            "value": baseline, "value_text": f"{baseline:.2f}", "round": 0, "is_baseline": True,
            "baseline": baseline, "raw": baseline, "raw_text": f"{baseline:.2f}",
            "demand_variance": 0.0, "order_variance": 0.0,
            "damp": 0.0, "damp_text": "0%", "components": [], "damp_components": [],
            "policy": selected, "policy_label": str(selected_option.get("label") or selected),
            "effects_used": None,
            "explanation": str(texts.get("baseline_note") or "Round 1 is the baseline."),
            "threshold": float((raw.get("effects") or {}).get("threshold", 1.05)),
        }
    else:
        latest = dict(latest)
        latest["policy"] = selected
        latest["policy_label"] = str(selected_option.get("label") or selected)
    state = effect_state(content, team, selected)
    preview = effect_text(content, state)
    cost = policy_cost(content, selected)
    cost_value = round(cost * 1_000_000)
    bullwhip = {
        **latest,
        "label": str(raw.get("label") or "Bullwhip Index"),
        "kpi": str(raw.get("kpi") or "K23_bullwhip"),
        "prior": state.get("prior"),
        "threshold": state.get("threshold"),
        "policy": selected,
        "policy_label": str(selected_option.get("label") or selected),
        "effects_enabled": bool(selected_option.get("effects_enabled")),
        "effect_active": bool(state.get("effects_enabled") and state.get("intensity", 0.0) > 0),
        "effect_preview": preview,
        "intensity": state.get("intensity", 0.0),
        "penalties": {
            "forecast_penalty": state.get("forecast_penalty", 0.0),
            "supplier_stability_penalty": state.get("supplier_stability_penalty", 0.0),
            "buffer_share": state.get("buffer_share", 0.0),
        },
        "components_note": "The index is measured at each round close and its prior value is used for this round's effects.",
    }
    return {
        "policy": {
            "label": str(((raw.get("policy") or {}).get("label")) or "Supply-chain demand signals"),
            "intro": str(((raw.get("policy") or {}).get("intro")) or ""),
            "options": rows,
            "selected": selected,
            "current": current,
            "cost_per_round": cost,
            "cost_text": f"${cost_value:,} per round" if cost_value else "No additional cost",
            "effects_enabled": bool(selected_option.get("effects_enabled")),
            "prerequisite_note": str(selected_option.get("requires_text") or ""),
        },
        "bullwhip": bullwhip,
        "crm": crm_state(content, team, round_number, E),
    }
