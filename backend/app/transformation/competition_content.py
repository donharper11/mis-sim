"""Validation for the 0.9.0 `competition:` block in transformation content."""
from __future__ import annotations

from typing import Any

REQUIRED_BLOCK_KEYS = {
    "meta", "constants", "strategies", "objectives", "addons", "data", "unit_groups",
    "unit_cap_prefs", "segments", "incumbents", "suppliers", "options", "kpis", "perspectives",
    "hires", "programs",
}
REQUIRED_CONSTANT_KEYS = {
    "market", "plant", "finance", "support", "training", "rollout_assets", "data",
    "change", "strategy", "objectives", "coherence",
}
KPI_SPEC_FIELDS = {"name", "perspective", "weight", "low", "high", "step", "shadow_value"}
KPI_RELATIVE_VALUES = {None, "revenue", "share"}


def _close(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(float(a) - float(b)) <= tol


def _weights_sum(weights: dict[str, Any], label: str, tol: float = 1e-5) -> None:
    if not isinstance(weights, dict) or not weights:
        raise ValueError(f"competition {label} must be a non-empty map")
    for key, value in weights.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or float(value) < 0:
            raise ValueError(f"competition {label}.{key} must be a non-negative number")
    total = sum(float(v) for v in weights.values())
    if abs(total - 1.0) > tol:
        raise ValueError(f"competition {label} weights must sum to 1, got {total:.6f}")


def validate_competition_block(content: dict[str, Any], block: Any) -> None:
    """Cross-reference the competition block against the production transformation content."""
    if not isinstance(block, dict):
        raise ValueError("competition block must be an object")
    missing = REQUIRED_BLOCK_KEYS - set(block)
    if missing:
        raise ValueError(f"competition block missing keys: {sorted(missing)}")

    units = content["units"]
    base_options = content["options"]
    base_addons = content["decision_fields"]["addons"]
    base_hires = content["hires"]
    base_programs = content["programs"]["items"]
    objectives = {row["key"] for row in content["objectives"]["selectable"]}
    strategies = set(content["display"]["strategy_notes"])
    entities = set(content["data"]["entities"])
    rounds = int(content["rounds"])

    # --- constants ---------------------------------------------------------
    constants = block["constants"]
    if not isinstance(constants, dict):
        raise ValueError("competition.constants must be an object")
    missing_c = REQUIRED_CONSTANT_KEYS - set(constants)
    if missing_c:
        raise ValueError(f"competition.constants missing keys: {sorted(missing_c)}")
    for section, rows in constants.items():
        if isinstance(rows, dict):
            for key, value in rows.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool) and value < 0:
                    raise ValueError(f"competition.constants.{section}.{key} must be non-negative")
    for key in ("free_through_round", "change_until_round", "lock_round", "disruption_rounds",
                "min_selected", "max_selected"):
        for section in ("strategy", "objectives"):
            value = constants[section].get(key)
            if value is not None and int(value) < 0:
                raise ValueError(f"competition.constants.{section}.{key} must be non-negative")

    # --- options -----------------------------------------------------------
    options = block["options"]
    if not isinstance(options, dict):
        raise ValueError("competition.options must be a map keyed by option key")
    if set(options) != set(base_options):
        raise ValueError(f"competition.options must cover every transformation option: "
                         f"missing={sorted(set(base_options) - set(options))} extra={sorted(set(options) - set(base_options))}")
    all_caps = {cap for option in base_options.values() for cap in option["caps"]}
    all_caps |= {cap for addon in base_addons.values() for cap in addon["caps"]}
    for key, opt in options.items():
        base = base_options[key]
        for field in ("capex", "opex", "lead"):
            if not _close(opt.get(field, -1), base[field]):
                raise ValueError(f"competition.options.{key}.{field} must equal the transformation option ({base[field]})")
        if {cap: float(v) for cap, v in (opt.get("caps") or {}).items()} != {cap: float(v) for cap, v in base["caps"].items()}:
            raise ValueError(f"competition.options.{key}.caps must equal the transformation option caps")
        unknown_caps = set(opt.get("caps") or {}) - all_caps
        if unknown_caps:
            raise ValueError(f"competition.options.{key} has unknown capabilities {sorted(unknown_caps)}")
        mix = opt.get("family_mix") or {}
        _weights_sum(mix, f"options.{key}.family_mix")
        if set(mix) - {"ops", "customer", "supply", "data_ai", "innovation"}:
            raise ValueError(f"competition.options.{key}.family_mix has unknown families {sorted(set(mix) - {'ops', 'customer', 'supply', 'data_ai', 'innovation'})}")
        scope = opt.get("unit_scope") or {}
        _weights_sum(scope, f"options.{key}.unit_scope")
        if set(scope) - set(units):
            raise ValueError(f"competition.options.{key}.unit_scope names unknown units {sorted(set(scope) - set(units))}")
        if float(opt.get("change_load", 0.0)) <= 0:
            raise ValueError(f"competition.options.{key}.change_load must be positive")
        gate = opt.get("objective_gate")
        if gate:
            keys = list((gate.get("all_of") or []) + (gate.get("any_of") or [])) if isinstance(gate, dict) else [str(gate)]
            if set(keys) - objectives:
                raise ValueError(f"competition.options.{key}.objective_gate names unknown objectives {sorted(set(keys) - objectives)}")
        for group in opt.get("requires_live") or []:
            if not group or set(group) - set(base_options):
                raise ValueError(f"competition.options.{key}.requires_live names unknown options {group}")
        for entity in (opt.get("max_error") or {}):
            if entity not in entities:
                raise ValueError(f"competition.options.{key}.max_error names unknown entity {entity}")
        for field in ("service_life",):
            if field in opt and int(opt[field]) <= 0:
                raise ValueError(f"competition.options.{key}.{field} must be positive")

    # --- addons ------------------------------------------------------------
    addons = block["addons"]
    if set(addons) != set(base_addons):
        raise ValueError(f"competition.addons must cover every production add-on: "
                         f"missing={sorted(set(base_addons) - set(addons))} extra={sorted(set(addons) - set(base_addons))}")
    for key, addon in addons.items():
        base = base_addons[key]
        if not _close(addon.get("capex", -1), base["capex"]) or not _close(addon.get("opex", -1), base["opex"]):
            raise ValueError(f"competition.addons.{key} capex/opex must equal the transformation add-on")
        if {cap: float(v) for cap, v in (addon.get("caps") or {}).items()} != {cap: float(v) for cap, v in base["caps"].items()}:
            raise ValueError(f"competition.addons.{key}.caps must equal the transformation add-on caps")

    # --- strategies / objectives -----------------------------------------
    if set(block["strategies"]) != strategies:
        raise ValueError(f"competition.strategies must match strategies: {sorted(set(block['strategies']) ^ strategies)}")
    for key, row in block["strategies"].items():
        mix = row.get("family_weights") or {}
        _weights_sum(mix, f"strategies.{key}.family_weights")
        if set(mix) != {"ops", "customer", "supply", "data_ai", "innovation"}:
            raise ValueError(f"competition.strategies.{key}.family_weights must name all five families")
        if set(row.get("objective_fit") or {}) - objectives:
            raise ValueError(f"competition.strategies.{key}.objective_fit names unknown objectives")
        seg_keys = {seg["key"] for seg in block["segments"]}
        if set(row.get("segment_affinity") or {}) - seg_keys:
            raise ValueError(f"competition.strategies.{key}.segment_affinity names unknown segments")
        policy = row.get("price_policy") or {}
        for field in ("pass_through", "quality_premium", "service_premium", "innovation_premium", "min_margin"):
            if field not in policy:
                raise ValueError(f"competition.strategies.{key}.price_policy missing {field}")
    if set(block["objectives"]) != objectives:
        raise ValueError(f"competition.objectives must match objectives: {sorted(set(block['objectives']) ^ objectives)}")

    # --- units -------------------------------------------------------------
    group_units = block["unit_groups"]
    if set(group_units) != set(units):
        raise ValueError(f"competition.unit_groups must cover all production units: {sorted(set(group_units) ^ set(units))}")
    for key, row in group_units.items():
        if int(row.get("users", -1)) != int(units[key]["pool"]):
            raise ValueError(f"competition.unit_groups.{key}.users must equal pool {units[key]['pool']}")
        if float(row.get("change_capacity", 0)) <= 0:
            raise ValueError(f"competition.unit_groups.{key}.change_capacity must be positive")
        if not 0 <= float(row.get("workaround", -1)) <= 1:
            raise ValueError(f"competition.unit_groups.{key}.workaround must be between 0 and 1")
    prefs = block["unit_cap_prefs"]
    if set(prefs) != set(units):
        raise ValueError(f"competition.unit_cap_prefs must cover all units: {sorted(set(prefs) ^ set(units))}")
    for unit, weights in prefs.items():
        _weights_sum(weights, f"unit_cap_prefs.{unit}")
        if set(weights) - all_caps:
            raise ValueError(f"competition.unit_cap_prefs.{unit} names unknown capabilities {sorted(set(weights) - all_caps)}")

    # --- segments / incumbents / suppliers --------------------------------
    segments = block["segments"]
    if not isinstance(segments, list) or len(segments) != 4:
        raise ValueError("competition.segments must list four segments")
    seg_keys = [seg["key"] for seg in segments]
    if len(set(seg_keys)) != 4:
        raise ValueError("competition.segments keys must be unique")
    attr_names = {"price_value", "quality", "availability", "ease", "service", "innovation"}
    for seg in segments:
        if float(seg.get("base_units", 0)) <= 0 or float(seg.get("beta", 0)) <= 0:
            raise ValueError(f"competition segment {seg.get('key')} base_units and beta must be positive")
        if not 0 <= float(seg.get("inertia", -1)) <= 1:
            raise ValueError(f"competition segment {seg.get('key')} inertia must be 0..1")
        _weights_sum(seg.get("weights") or {}, f"segments.{seg['key']}.weights")
        if set(seg.get("weights") or {}) - attr_names:
            raise ValueError(f"competition segment {seg['key']} weights name unknown attributes")
        if set(seg.get("ideals") or {}) != set(seg.get("weights") or {}):
            raise ValueError(f"competition segment {seg['key']} ideals must match weights")
        for attr, value in (seg.get("ideals") or {}).items():
            if not 0 <= float(value) <= 1:
                raise ValueError(f"competition segment {seg['key']} ideal {attr} must be 0..1")
        if float(seg.get("bass_p", 0)) <= 0 or float(seg.get("bass_q", 0)) < 0:
            raise ValueError(f"competition segment {seg['key']} Bass p/q invalid")

    incumbents = block["incumbents"]
    if not isinstance(incumbents, list) or len(incumbents) != 2:
        raise ValueError("competition.incumbents must list two incumbents")
    if [inc.get("name") for inc in incumbents] != list(content["display"]["incumbents"]):
        raise ValueError("competition.incumbents names must match display.incumbents")
    for inc in incumbents:
        if set(inc.get("attributes") or {}) != attr_names:
            raise ValueError(f"competition incumbent {inc.get('key')} attributes must name all six customer attributes")
        if set(inc.get("drift") or {}) - attr_names:
            raise ValueError(f"competition incumbent {inc.get('key')} drift names unknown attributes")

    supplier_defs = block["suppliers"]
    if float(supplier_defs.get("total_capacity_base", 0)) <= 0 or float(supplier_defs.get("allocation_power", 0)) <= 0:
        raise ValueError("competition.suppliers capacity and allocation power must be positive")
    supplier_list = supplier_defs.get("list") or []
    if len(supplier_list) != 3:
        raise ValueError("competition.suppliers.list must list three suppliers")
    if not _close(sum(float(s.get("capacity_share", 0)) for s in supplier_list), 1.0):
        raise ValueError("competition supplier capacity shares must sum to 1")
    supplier_keys = {s["key"] for s in supplier_list}
    for supplier in supplier_list:
        _weights_sum(supplier.get("weights") or {}, f"suppliers.{supplier['key']}.weights")
        if set(supplier["weights"]) != {"visibility", "payment", "stability"}:
            raise ValueError(f"competition supplier {supplier['key']} weights must cover visibility/payment/stability")
    for event in supplier_defs.get("scarcity_events") or []:
        if event.get("supplier") not in supplier_keys:
            raise ValueError(f"competition scarcity event names unknown supplier {event.get('supplier')}")
        if not 1 <= int(event.get("round", 0)) <= rounds:
            raise ValueError(f"competition scarcity event round {event.get('round')} outside 1..{rounds}")
        if float(event.get("multiplier", 0)) <= 0 or float(event.get("premium", 0)) < 0:
            raise ValueError("competition scarcity event multiplier/premium invalid")

    # --- KPI scales / perspectives ----------------------------------------
    perspectives = block["perspectives"]
    if set(perspectives) != {"financial", "customer", "internal", "learning"}:
        raise ValueError("competition.perspectives must name the four BSC perspectives")
    _weights_sum(perspectives, "perspectives")
    kpis = block["kpis"]
    if not isinstance(kpis, dict) or len(kpis) < 15:
        raise ValueError("competition.kpis must define the full scorecard")
    grouped: dict[str, float] = {name: 0.0 for name in perspectives}
    for key, spec in kpis.items():
        missing_spec = KPI_SPEC_FIELDS - set(spec)
        if missing_spec:
            raise ValueError(f"competition.kpis.{key} missing fields {sorted(missing_spec)}")
        if spec["perspective"] not in perspectives:
            raise ValueError(f"competition.kpis.{key} names unknown perspective {spec['perspective']}")
        if float(spec["weight"]) <= 0:
            raise ValueError(f"competition.kpis.{key}.weight must be positive")
        higher = bool(spec.get("higher_is_better", True))
        low, high = float(spec["low"]), float(spec["high"])
        if (higher and high <= low) or (not higher and high >= low):
            raise ValueError(f"competition.kpis.{key} interval does not match higher_is_better")
        if spec.get("relative") not in KPI_RELATIVE_VALUES:
            raise ValueError(f"competition.kpis.{key}.relative is invalid")
        if float(spec["step"]) <= 0 or float(spec["shadow_value"]) < 0:
            raise ValueError(f"competition.kpis.{key} step/shadow_value invalid")
        grouped[spec["perspective"]] += float(spec["weight"])
    for perspective, total in grouped.items():
        if abs(total - 1.0) > 1e-5:
            raise ValueError(f"competition KPI weights for {perspective} must sum to 1, got {total:.6f}")

    # --- data dependencies -------------------------------------------------
    data = block["data"]
    if set(data.get("entities") or {}) != entities:
        raise ValueError("competition.data.entities must match transformation data entities")
    for entity, error in data["entities"].items():
        if not 0 <= float(error) <= 1:
            raise ValueError(f"competition.data.entities.{entity} must be 0..1")
    for cap, mapping in (data.get("cap_entity") or {}).items():
        if cap not in all_caps:
            raise ValueError(f"competition.data.cap_entity names unknown capability {cap}")
        if mapping == "ALL" or mapping == ["ALL"]:
            continue
        rows = list(mapping) if isinstance(mapping, (list, tuple)) else [mapping]
        if set(rows) - entities:
            raise ValueError(f"competition.data.cap_entity.{cap} names unknown entities {sorted(set(rows) - entities)}")

    # --- hires / programmes ------------------------------------------------
    hires = block["hires"]
    if set(hires) != set(base_hires):
        raise ValueError(f"competition.hires must cover every production hire: {sorted(set(hires) ^ set(base_hires))}")
    for key, row in hires.items():
        if not _close(row.get("cost", -1), base_hires[key]["cost"]):
            raise ValueError(f"competition.hires.{key}.cost must equal the production hire cost")
        if float(row.get("support_hours", 0)) < 0 or float(row.get("change_capacity_bonus", 0)) < 0:
            raise ValueError(f"competition.hires.{key} effect values must be non-negative")
        if set(row.get("capability_bonus") or {}) - all_caps:
            raise ValueError(f"competition.hires.{key}.capability_bonus names unknown capabilities")
        if not (float(row.get("support_hours", 0)) > 0 or float(row.get("change_capacity_bonus", 0)) > 0
                or row.get("capability_bonus")):
            raise ValueError(f"competition.hires.{key} has no model effect (cosmetic hire)")
    programs = block["programs"]
    if set(programs) - set(base_programs):
        raise ValueError(f"competition.programs names unknown programmes {sorted(set(programs) - set(base_programs))}")
    for key, row in programs.items():
        base = base_programs.get(key)
        if base is None:
            continue
        if not _close(row.get("cost", -1), base.get("cost", -1)):
            raise ValueError(f"competition.programs.{key}.cost must equal the production programme cost")
        if int(row.get("active_rounds", 0)) != int(base.get("duration_rounds", row.get("active_rounds", 0))):
            raise ValueError(f"competition.programs.{key}.active_rounds must equal the programme duration")
        has_effect = any(float(row.get(field, 0) or 0) > 0 for field in
                         ("capture_bonus", "adoption_bonus", "alignment_bonus", "lead_reduction",
                          "change_capacity_bonus", "trust_bonus", "turnover_bonus")) \
            or bool(row.get("kpi_effects")) or row.get("governance_drift_multiplier") is not None
        if not has_effect:
            raise ValueError(f"competition.programs.{key} has no model effect (cosmetic programme)")
