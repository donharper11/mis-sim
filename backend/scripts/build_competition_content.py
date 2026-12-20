"""Build the 0.9.0 `competition:` block for the competitive causal transformation model.

Reads the authored prototype tables (backend/prototype/competitive_model/pack.yaml) for
the agreed model content (segments, suppliers, incumbents, KPI scales and constants) and
adapts them to the production 0.8.0 case data: all 42 options, 9 value-chain units, 5
add-ons, 4 strategies/objectives and the production option cost/cap/gate/unlock facts.

Run via scripts/build_competition_pack.py (or build_quellis_pack.build for 0.9.0).
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
PROTOTYPE_PACK = ROOT / "prototype" / "competitive_model" / "pack.yaml"

FAMILIES = ("ops", "customer", "supply", "data_ai", "innovation")

FAMILY_MIX: dict[str, dict[str, float]] = {
    "cloud": {"ops": 0.20, "data_ai": 0.80},
    "onprem": {"ops": 0.30, "data_ai": 0.70},
    "hybrid_plat": {"ops": 0.30, "data_ai": 0.70},
    "sap": {"ops": 0.30, "supply": 0.15, "data_ai": 0.55},
    "netsuite": {"ops": 0.25, "supply": 0.15, "data_ai": 0.60},
    "kingdee": {"ops": 0.30, "supply": 0.20, "data_ai": 0.50},
    "custom_erp": {"ops": 0.25, "supply": 0.10, "data_ai": 0.55, "innovation": 0.10},
    "hybrid_erp": {"ops": 0.25, "supply": 0.15, "data_ai": 0.60},
    "siemens_mes": {"ops": 1.00},
    "hybrid_mes": {"ops": 1.00},
    "scm_suite": {"ops": 0.25, "supply": 0.65, "data_ai": 0.10},
    "extranet": {"supply": 0.80, "data_ai": 0.20},
    "edi": {"supply": 0.55, "customer": 0.35, "data_ai": 0.10},
    "salesforce": {"customer": 1.00},
    "hubspot": {"customer": 1.00},
    "workday": {"ops": 0.20, "customer": 0.15, "data_ai": 0.30, "innovation": 0.35},
    "warehouse": {"data_ai": 0.75, "ops": 0.25},
    "lake": {"data_ai": 0.70, "innovation": 0.30},
    "integration": {"data_ai": 0.80, "ops": 0.20},
    "mdm": {"data_ai": 0.85, "ops": 0.15},
    "bi_olap": {"data_ai": 0.80, "customer": 0.10, "ops": 0.10},
    "ml_forecast": {"data_ai": 0.70, "customer": 0.15, "ops": 0.15},
    "ai_vision": {"ops": 0.65, "data_ai": 0.35},
    "ai_invoice": {"ops": 0.30, "supply": 0.20, "data_ai": 0.50},
    "ai_churn": {"customer": 0.60, "data_ai": 0.40},
    "collab": {"ops": 0.20, "customer": 0.20, "supply": 0.20, "data_ai": 0.20, "innovation": 0.20},
    "knowledge": {"ops": 0.20, "customer": 0.15, "supply": 0.15, "data_ai": 0.25, "innovation": 0.25},
    "data_mart": {"data_ai": 0.80, "customer": 0.10, "ops": 0.10},
    "process_automation_kit": {"ops": 0.85, "data_ai": 0.15},
    "quality_control_tower": {"ops": 0.80, "data_ai": 0.20},
    "innovation_lab": {"innovation": 0.70, "ops": 0.10, "data_ai": 0.20},
    "servitization_platform": {"innovation": 0.50, "customer": 0.40, "data_ai": 0.10},
    "supplier_exchange": {"supply": 0.75, "data_ai": 0.25},
    "customer_value_platform": {"customer": 0.75, "data_ai": 0.25},
    "decision_modeler": {"data_ai": 0.70, "ops": 0.15, "customer": 0.15},
    "executive_cockpit": {"data_ai": 0.65, "ops": 0.15, "customer": 0.10, "supply": 0.10},
    "nosql_store": {"data_ai": 0.80, "ops": 0.20},
    "hadoop_platform": {"data_ai": 0.75, "ops": 0.15, "innovation": 0.10},
    "data_mining_workbench": {"data_ai": 0.65, "customer": 0.20, "ops": 0.15},
    "power_bi": {"data_ai": 0.75, "customer": 0.15, "ops": 0.10},
    "tableau": {"data_ai": 0.75, "customer": 0.15, "ops": 0.10},
    "edge_kit": {"ops": 0.80, "data_ai": 0.20},
}

CHANGE_LOAD: dict[str, int] = {
    "cloud": 10, "onprem": 16, "hybrid_plat": 15,
    "sap": 30, "netsuite": 26, "kingdee": 24, "custom_erp": 38, "hybrid_erp": 30,
    "siemens_mes": 28, "hybrid_mes": 30,
    "scm_suite": 24, "extranet": 12, "edi": 8,
    "salesforce": 12, "hubspot": 9, "workday": 14,
    "warehouse": 10, "lake": 10, "integration": 8, "mdm": 10, "bi_olap": 8,
    "ml_forecast": 8, "data_mart": 10, "collab": 12, "knowledge": 8, "nosql_store": 8,
    "hadoop_platform": 12, "data_mining_workbench": 8, "power_bi": 6, "tableau": 7,
    "decision_modeler": 9, "executive_cockpit": 7,
    "ai_vision": 14, "ai_invoice": 7, "ai_churn": 7, "edge_kit": 7,
    "process_automation_kit": 14, "quality_control_tower": 12,
    "innovation_lab": 14, "servitization_platform": 14,
    "supplier_exchange": 12, "customer_value_platform": 12,
}

UNIT_GROUPS: dict[str, dict[str, Any]] = {
    "inbound_logistics": {"name": "Inbound logistics", "users": 30, "change_capacity": 50, "workaround": 0.48},
    "operations": {"name": "Operations", "users": 90, "change_capacity": 120, "workaround": 0.50},
    "outbound_logistics": {"name": "Outbound logistics", "users": 22, "change_capacity": 38, "workaround": 0.46},
    "sales_marketing": {"name": "Sales and marketing", "users": 30, "change_capacity": 52, "workaround": 0.55},
    "service": {"name": "Service", "users": 24, "change_capacity": 40, "workaround": 0.52},
    "finance": {"name": "Finance", "users": 35, "change_capacity": 52, "workaround": 0.50},
    "human_resources": {"name": "Human resources", "users": 12, "change_capacity": 20, "workaround": 0.55},
    "technology": {"name": "Technology", "users": 16, "change_capacity": 26, "workaround": 0.35},
    "procurement": {"name": "Procurement", "users": 14, "change_capacity": 24, "workaround": 0.48},
}

UNIT_BASE_GROUP = {
    "inbound_logistics": "supply",
    "operations": "operations",
    "outbound_logistics": "supply",
    "sales_marketing": "commercial",
    "service": "commercial",
    "finance": "finance_corporate",
    "human_resources": "finance_corporate",
    "technology": "finance_corporate",
    "procurement": "supply",
}

# Extra production capabilities that the prototype's four groups did not enumerate.
UNIT_EXTRA_PREFS: dict[str, dict[str, float]] = {
    "inbound_logistics": {"visual_analytics": 0.03, "enterprise_collaboration": 0.04, "knowledge_mgmt": 0.03, "budgeting_planning": 0.02},
    "operations": {"visual_analytics": 0.04, "data_mining": 0.03, "big_data_processing": 0.03, "nosql_store": 0.02,
                   "enterprise_collaboration": 0.03, "knowledge_mgmt": 0.02},
    "outbound_logistics": {"visual_analytics": 0.03, "enterprise_collaboration": 0.04, "knowledge_mgmt": 0.03, "budgeting_planning": 0.02},
    "sales_marketing": {"visual_analytics": 0.05, "data_mining": 0.04, "enterprise_collaboration": 0.04, "knowledge_mgmt": 0.03,
                        "budgeting_planning": 0.02, "servitization": 0.04, "reporting_olap": 0.03,
                        "demand_forecasting": 0.05},
    "service": {"visual_analytics": 0.04, "data_mining": 0.03, "enterprise_collaboration": 0.04, "knowledge_mgmt": 0.04,
                "reporting_olap": 0.02, "demand_forecasting": 0.03},
    "finance": {"visual_analytics": 0.05, "budgeting_planning": 0.06, "big_data_processing": 0.03, "data_mining": 0.02,
                "enterprise_collaboration": 0.02, "knowledge_mgmt": 0.02},
    "human_resources": {"hr_core": 0.26, "recruiting": 0.20, "learning_mgmt": 0.20, "knowledge_mgmt": 0.08,
                        "enterprise_collaboration": 0.08, "visual_analytics": 0.03},
    "technology": {"nosql_store": 0.10, "big_data_processing": 0.10, "data_mining": 0.05, "visual_analytics": 0.05,
                   "enterprise_collaboration": 0.05, "knowledge_mgmt": 0.04},
    "procurement": {"budgeting_planning": 0.04, "enterprise_collaboration": 0.03, "knowledge_mgmt": 0.03, "visual_analytics": 0.02},
}

CAP_ENTITY_EXTRA = {
    "visual_analytics": "ALL", "big_data_processing": "ALL", "nosql_store": ["item", "customer", "production"],
    "data_mining": ["customer", "production", "vendor"], "budgeting_planning": ["vendor", "production"],
    "enterprise_collaboration": "ALL", "knowledge_mgmt": "ALL",
    "hr_core": ["employee"], "recruiting": ["employee"], "learning_mgmt": ["employee"],
    "quality_spc": ["production"],
}

# Every production hire keeps its authored cost and gets a model effect (no cosmetic hires).
HIRE_EFFECTS = {
    "support": {"support_hours": 400, "change_capacity_bonus": 0.0, "capability_bonus": {}},
    "integration": {"support_hours": 400, "change_capacity_bonus": 0.05,
                    "capability_bonus": {"data_integration": 0.04, "master_data_mgmt": 0.04}},
    "developer": {"support_hours": 0, "change_capacity_bonus": 0.05,
                  "capability_bonus": {"production_execution": 0.03, "process_automation": 0.03}},
    "data_engineer": {"support_hours": 0, "change_capacity_bonus": 0.05,
                      "capability_bonus": {"data_store": 0.04, "demand_forecasting": 0.03, "reporting_olap": 0.03}},
}

KPI_EFFECT_MAP = {
    "K20_turnover": "turnover", "K19_trained": "trained", "K11_yield": "yield", "K18_uptime": "uptime",
    "K15_ap_match": "ap_match", "K16_close_days": "close_days", "K17_fc_acc": "forecast_accuracy",
    "K14_supply_fill": "supplier_fill", "K8_on_time": "on_time", "K9_fill": "fill", "NPS": "nps",
    "K6_churn": "churn", "K5_share": "share", "DQ_index": "dq_index",
    "visibility": "visibility",
}


def _load_prototype() -> dict[str, Any]:
    if not PROTOTYPE_PACK.is_file():
        raise FileNotFoundError(f"prototype competition pack is missing: {PROTOTYPE_PACK}")
    return yaml.safe_load(PROTOTYPE_PACK.read_text(encoding="utf-8"))


def _normalize(weights: dict[str, float]) -> dict[str, float]:
    total = sum(float(v) for v in weights.values() if float(v) > 0)
    if total <= 0:
        raise ValueError("cannot normalize empty weights")
    return {k: float(v) / total for k, v in weights.items() if float(v) > 0}


def _unit_scope(option: dict[str, Any], units: dict[str, Any]) -> dict[str, float]:
    served = list(option.get("units") or [])
    if not served:
        raise ValueError(f"option {option.get('name')} serves no units")
    weights = {u: float(units[u]["pool"]) for u in served if u in units}
    if set(served) - set(units):
        raise ValueError(f"option serves unknown units {sorted(set(served) - set(units))}")
    return _normalize(weights)


def _unit_prefs(proto: dict[str, Any], production_caps: set[str]) -> dict[str, dict[str, float]]:
    base = proto["unit_cap_prefs"]
    out: dict[str, dict[str, float]] = {}
    for unit in UNIT_GROUPS:
        group = UNIT_BASE_GROUP[unit]
        prefs = {("quality_spc" if cap == "quality_control" else cap): float(w)
                 for cap, w in base[group].items()}
        # Different units in the same base group get distinct emphasis.
        if unit == "human_resources":
            prefs = {k: v * 0.30 for k, v in prefs.items() if k in ("learning_mgmt", "knowledge_mgmt", "enterprise_collaboration")}
        elif unit == "inbound_logistics":
            prefs = {k: v * 0.85 for k, v in prefs.items()}
        elif unit == "outbound_logistics":
            prefs = {k: v * 0.85 for k, v in prefs.items()}
        elif unit == "procurement":
            prefs = {k: v * 0.85 for k, v in prefs.items()}
        elif unit == "technology":
            prefs = {k: v * 0.75 for k, v in prefs.items()}
        for cap, w in UNIT_EXTRA_PREFS[unit].items():
            prefs[cap] = prefs.get(cap, 0.0) + w
        out[unit] = prefs
    # Every production capability gets a real preference somewhere; extras default to tech.
    for cap in sorted(production_caps):
        if not any(prefs.get(cap, 0.0) > 0 for prefs in out.values()):
            out["technology"][cap] = out["technology"].get(cap, 0.0) + 0.04
    return {unit: _normalize(prefs) for unit, prefs in out.items()}


def _programs(base: dict[str, Any], proto: dict[str, Any]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    items = ((base.get("programs") or {}).get("items") or {})
    for key, row in items.items():
        effects = row.get("effects") or {}
        entry: dict[str, Any] = {
            "key": key, "code": row.get("code"), "name": row.get("name"),
            "cost": float(row.get("cost", 0.0)),
            "active_rounds": int(row.get("duration_rounds") or 1),
            "target_kind": row.get("target_kind") or "none",
            "capture_bonus": float(effects.get("capture_bonus", 0.0) or 0.0),
            "adoption_bonus": float(effects.get("adoption_bonus", 0.0) or 0.0),
            "alignment_bonus": float(effects.get("alignment_bonus", 0.0) or 0.0),
            "alignment_objective": effects.get("alignment_objective"),
            "alignment_min_fit": float(effects.get("alignment_min_fit", 0.0) or 0.0),
            "lead_reduction": int(effects.get("hire_lead_reduction", 0) or 0),
            "change_capacity_bonus": float(effects.get("change_capacity_bonus", 0.0) or 0.0),
            "trust_bonus": float(effects.get("trust_bonus", 0.0) or 0.0),
            "turnover_bonus": 0.0,
            "kpi_effects": {},
            "governance_drift_multiplier": effects.get("governance_drift_multiplier"),
        }
        for kpi, value in (effects.get("kpi_effects") or {}).items():
            if kpi == "K20_turnover":
                entry["turnover_bonus"] = max(entry["turnover_bonus"], -float(value))
            elif kpi in KPI_EFFECT_MAP:
                entry["kpi_effects"][KPI_EFFECT_MAP[kpi]] = float(value)
        out[key] = entry
    # Prototype change-sprint program is retained as an authored 0.9 programme.
    sprint = deepcopy((proto.get("constants", {}).get("programs") or {}).get("change_sprint"))
    if sprint and "change_sprint" not in out:
        out["change_sprint"] = {
            "key": "change_sprint", "code": "PB-09", "name": "Change sprint",
            "cost": float(sprint["cost"]), "active_rounds": int(sprint["active_rounds"]),
            "target_kind": "none", "capture_bonus": 0.0, "adoption_bonus": 0.0,
            "alignment_bonus": 0.0, "alignment_objective": None, "alignment_min_fit": 0.0,
            "lead_reduction": 0, "change_capacity_bonus": float(sprint.get("change_capacity_bonus", 0.0)),
            "trust_bonus": float(sprint.get("trust_bonus", 0.0)), "turnover_bonus": 0.0,
            "kpi_effects": {}, "governance_drift_multiplier": None,
        }
    return out


def build_competition_block(base: dict[str, Any]) -> dict[str, Any]:
    """Build the `competition:` block for the 0.9.0 transformation pack."""
    proto = _load_prototype()
    production_caps: set[str] = set()
    for option in base["options"].values():
        production_caps.update(option.get("caps") or {})
    for addon in base["decision_fields"]["addons"].values():
        production_caps.update(addon.get("caps") or {})

    missing_mix = set(base["options"]) - set(FAMILY_MIX)
    missing_load = set(base["options"]) - set(CHANGE_LOAD)
    if missing_mix or missing_load:
        raise ValueError(f"competition option mapping incomplete: mix={sorted(missing_mix)} load={sorted(missing_load)}")

    options: dict[str, dict[str, Any]] = {}
    unlocks = base.get("unlocks") or {}
    for key, option in base["options"].items():
        mix = _normalize(FAMILY_MIX[key])
        unit_scope = _unit_scope(option, base["units"])
        unlock = unlocks.get(key) or {}
        options[key] = {
            "key": key,
            "name": option["name"],
            "category": option.get("category") or str(option.get("need")),
            "family_mix": mix,
            "capex": float(option["capex"]),
            "opex": float(option["opex"]),
            "lead": int(option["lead"]),
            "service_life": 8,
            "caps": {cap: float(level) for cap, level in option["caps"].items()},
            "unit_scope": unit_scope,
            "change_load": float(CHANGE_LOAD[key]),
            "objective_gate": deepcopy(option.get("objective_gate")),
            "objective_fit": deepcopy(option.get("objective_fit") or {}),
            "requires_live": [list(group) for group in (unlock.get("requires") or [])],
            "max_error": {entity: float(ceiling) for entity, ceiling in (unlock.get("max_error") or {}).items()},
        }

    addons = {}
    for key, row in base["decision_fields"]["addons"].items():
        addons[key] = {
            "name": row["label"],
            "capex": float(row["capex"]),
            "opex": float(row["opex"]),
            "caps": {cap: float(level) for cap, level in row["caps"].items()},
        }

    # Data dependency map: production facts first, then prototype extras, then explicit extras.
    cap_entity: dict[str, Any] = {}
    for cap, entities in (proto["data"].get("cap_entity") or {}).items():
        cap = "quality_spc" if cap == "quality_control" else cap
        cap_entity[cap] = "ALL" if entities == "ALL" or entities == ["ALL"] else (
            list(entities) if isinstance(entities, (list, tuple)) else [entities])
    for cap, entities in (base["data"].get("cap_entity") or {}).items():
        cap_entity[cap] = "ALL" if entities == "ALL" or entities == ["ALL"] else (
            list(entities) if isinstance(entities, (list, tuple)) else [entities])
    for cap in sorted(production_caps):
        if cap not in cap_entity:
            cap_entity[cap] = deepcopy(CAP_ENTITY_EXTRA.get(cap, "ALL"))
    # Canonical key order so rebuilds are byte-deterministic across hash seeds.
    cap_entity = {key: cap_entity[key] for key in sorted(cap_entity)}

    hires = {}
    for key, row in base["hires"].items():
        effect = HIRE_EFFECTS.get(key, {"support_hours": 0, "change_capacity_bonus": 0.05, "capability_bonus": {}})
        hires[key] = {"name": row["name"], "cost": float(row["cost"]), **deepcopy(effect)}

    # Programmes: merge production programme catalogue with prototype change sprint.
    programs = _programs(base, proto)
    constants = deepcopy(proto["constants"])
    # 0.9 classroom sizing: six-team sections share one demand pool among more firms.
    # Right-size fixed plant costs so competent sheets remain viable at six-team share;
    # 0.7/0.8 packs do not receive these 0.9-only constants.
    constants["plant"]["conversion_fixed"] = 1.4
    constants["plant"]["unit_run_base"] = 2.9
    constants["programs_max_per_round"] = int(((base.get("programs") or {}).get("max_per_round")) or 2)
    constants["programs"] = {
        "technical_college_partnership": {
            "cost": programs["technical_college_partnership"]["cost"],
            "lead_reduction": programs["technical_college_partnership"]["lead_reduction"],
            "active_rounds": programs["technical_college_partnership"]["active_rounds"],
            "turnover_bonus": programs["technical_college_partnership"]["turnover_bonus"],
        },
        "change_sprint": {
            "cost": programs["change_sprint"]["cost"],
            "change_capacity_bonus": programs["change_sprint"]["change_capacity_bonus"],
            "trust_bonus": programs["change_sprint"]["trust_bonus"],
            "active_rounds": programs["change_sprint"]["active_rounds"],
        },
    }
    constants["hires"] = {"support_hours_per_hire": 400, "change_capacity_bonus_per_hire": 0.05}
    # Rollout project-team asset and optional rich-field tables are production content facts.
    project_team = ((base.get("decision_fields") or {}).get("rollout_assets") or {}).get("project_team") or {}
    constants["rollout_assets"]["project_team"] = float(project_team.get("cost_max", 0.25))
    constants["rollout_assets"]["project_team_support_hours"] = float(project_team.get("support_hours_per_100", 80))

    strategies = deepcopy(proto["strategies"])
    # Confirm strategy keys match the production strategy notes.
    if set(strategies) != set(base["display"]["strategy_notes"]):
        raise ValueError(f"strategy keys drifted: {set(strategies) ^ set(base['display']['strategy_notes'])}")

    objectives = deepcopy(proto["objectives"])
    prod_objectives = {row["key"] for row in base["objectives"]["selectable"]}
    if set(objectives) != prod_objectives:
        raise ValueError(f"objective keys drifted: {set(objectives) ^ prod_objectives}")

    block = {
        "meta": {
            "name": "competitive_causal_090",
            "version": "0.9.0",
            "rounds": int(base["rounds"]),
            "currency": "USD millions",
            "volume_unit": "MWh",
        },
        "constants": constants,
        "strategies": strategies,
        "objectives": objectives,
        "addons": addons,
        "data": {
            "entities": dict(proto["data"]["entities"]),
            "cap_entity": cap_entity,
        },
        "unit_groups": deepcopy(UNIT_GROUPS),
        "unit_cap_prefs": _unit_prefs(proto, production_caps),
        "segments": deepcopy(proto["segments"]),
        "incumbents": deepcopy(proto["incumbents"]),
        "suppliers": deepcopy(proto["suppliers"]),
        "options": options,
        "kpis": deepcopy(proto["kpis"]),
        "perspectives": deepcopy(proto["perspectives"]),
        "hires": hires,
        "programs": programs,
        "tiers": deepcopy(base["decision_fields"]["tiers"]),
        "training_profile": deepcopy(base["decision_fields"]["training"]),
        "rollout_asset_costs": {key: float(row.get("cost_max", 0.0))
                                for key, row in (base["decision_fields"].get("rollout_assets") or {}).items()},
        "baseline_targets": {asset["key"]: list(asset.get("training_units") or [])
                             for asset in (base.get("baseline") or {}).get("assets") or []},
    }
    # Incumbent display names must match the production case.
    prod_incumbents = list(base["display"]["incumbents"])
    for incumbent, name in zip(block["incumbents"], prod_incumbents):
        incumbent["name"] = name
    return block
