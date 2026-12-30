"""The transformation model engine (P2 S1).

Re-implements design/10-battery-case/market_model.py v2 with every constant read from pack
content (`<pack>/transformation.yaml`, written by scripts/build_transformation_content.py).
Pure and deterministic: no database, no randomness. `run_round` advances every team in a
section by one round together, because customer share and supplier capacity are shared.

The chain, per round t (design/10 section numbers):
  1. decisions: budget, capex instalments, audits/cleansing/governance/hires, buys (§7, §8.4, §10)
  2. data quality per entity (§9)
  3. effective use E per capability: Bass adoption, capacity ratio, data-quality factor (§8.1-8.6)
  4. unit KPIs: gap closure + legacy drift + AI risk (§8.2, §8.3, §9.3)
  5. customer attractiveness -> share of a growing seasonal market (§4.1)
  6. forecast, plan, material orders (§4.2)
  7. supplier allocation, supplier by supplier (§4.3, S25)
  8. production, sales, stock, P&L (§4.3, §5)

Parity with the reference is enforced by tests/test_transformation_golden.py.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from app.transformation import ch2, ch9, challenges, inbox, lab, programs
from app.transformation.ch9 import Ch9Error
from app.transformation.inbox import InboxError
from app.transformation.programs import ProgramError
from app.transformation.lab import LabError
from app.transformation.challenges import ChallengeError
from app.transformation.governance import (
    GovernanceError,
    apply_policy as apply_governance_policy,
    block as governance_block,
    cleanse_factor as governance_cleanse_factor,
    drift_multiplier as governance_drift_multiplier,
    policy_cost as governance_policy_cost,
    policy_for_team as governance_policy_for_team,
    run_audit as run_governance_audit,
)
from app.transformation.objectives import (
    ObjectiveError,
    alignment_multiplier,
    apply_selection as apply_objective_selection,
    assign_competitive_advantage,
    gate_ok,
    gate_why,
    label_for,
    option_gate,
    rules as objective_rules,
    selectable as objective_selectable,
    validate_selection as validate_objective_selection,
)

CONTENT_FILE = "transformation.yaml"


class DecisionError(ValueError):
    """A decision the rules do not allow (unavailable option, over budget). Nothing is applied."""


def load_content(pack_dir: str | Path) -> dict[str, Any] | None:
    """The pack's transformation content, or None for a pack without the model."""
    path = Path(pack_dir) / CONTENT_FILE
    if not path.is_file():
        return None
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    check_content(data)
    return data


def check_content(c: dict[str, Any]) -> None:
    """Cross-references a pack author can get wrong; raises ValueError naming the problem."""
    units = set(c["units"])
    caps = {cap for o in c["options"].values() for cap in o["caps"]}
    for key, o in c["options"].items():
        missing = set(o["units"]) - units
        if missing:
            raise ValueError(f"option {key} serves unknown units {sorted(missing)}")
    for key, rule in c["unlocks"].items():
        if key not in c["options"]:
            raise ValueError(f"unlock rule for unknown option {key}")
        for group in rule["requires"]:
            if set(group) - set(c["options"]):
                raise ValueError(f"unlock rule {key} names unknown options")
    kpis = c["kpis"]
    if set(kpis["order"]) != set(kpis["rules"]):
        raise ValueError("kpis.order must list every KPI rule once")
    seen: set[str] = set()
    for name in kpis["order"]:
        for ref in kpis["rules"][name]["weights"]:
            if ref.startswith("@") and ref != "@fit_avg" and ref[1:] not in seen:
                raise ValueError(f"KPI {name} links to {ref[1:]} before it is computed")
            if not ref.startswith("@") and ref not in caps:
                raise ValueError(f"KPI {name} uses capability {ref}, which no option provides")
        seen.add(name)
    for cap, entities in c["data"]["cap_entity"].items():
        if entities != ["ALL"] and set(entities) - set(c["data"]["entities"]):
            raise ValueError(f"capability {cap} depends on an unknown data entity")
    _check_display(c)
    _check_decision_fields(c)
    _check_objectives(c)
    _check_governance(c)
    _check_ch9(c)
    _check_ch2(c)
    _check_inbox(c)
    _check_programs(c)
    _check_lab(c)
    _check_challenges(c)
    if "competition" in c:
        from app.transformation.competition_content import validate_competition_block
        validate_competition_block(c, c["competition"])


def _check_inbox(c: dict[str, Any]) -> None:
    """Validate optional pack 0.8.0 Inbox levels, personas, requests and effects."""
    inbox.validate_block(c)


def _check_programs(c: dict[str, Any]) -> None:
    """Validate optional pack 0.8.0 IT Powerhouse program catalogue and effects."""
    programs.validate_block(c)


def _check_lab(c: dict[str, Any]) -> None:
    """Validate optional pack 0.8.0 IT Lab module catalogue, costs and fields."""
    lab.validate_block(c)


def _check_challenges(c: dict[str, Any]) -> None:
    """Validate optional pack 0.8.0 Chapter 4 ethics and social challenge bank."""
    challenges.validate_block(c)


_FORMATS = {"money_millions", "percent", "number", "days", "quantity"}


def _check_bands(label: str, bands: Any, low: int, high: int) -> None:
    if not isinstance(bands, list) or not bands:
        raise ValueError(f"decision_fields.{label} needs level bands")
    previous_max = None
    for band in bands:
        if not isinstance(band, dict):
            raise ValueError(f"decision_fields.{label} bands must be objects")
        lo, hi = band.get("min"), band.get("max")
        if not isinstance(lo, int) or not isinstance(hi, int) or lo > hi:
            raise ValueError(f"decision_fields.{label} band bounds must be integers with min <= max")
        if not str(band.get("label") or "").strip() or not str(band.get("description") or "").strip():
            raise ValueError(f"decision_fields.{label} bands need a label and description")
        if previous_max is not None and lo != previous_max + 1:
            raise ValueError(f"decision_fields.{label} bands must cover the range without gaps")
        previous_max = hi
    if bands[0]["min"] > low or bands[-1]["max"] < high:
        raise ValueError(f"decision_fields.{label} bands must cover {low} to {high}")


def _check_decision_fields(c: dict[str, Any]) -> None:
    """Validate the optional rich decision field vocabularies (design/09 S35/S36/S40/S44)."""
    fields = c.get("decision_fields")
    if not isinstance(fields, dict):
        raise ValueError("transformation content needs a decision_fields block")
    caps = {cap for option in c["options"].values() for cap in option["caps"]}
    needs = {need["id"] for need in c.get("display", {}).get("needs", [])}
    for family in ("tiers", "addons", "rollout_assets"):
        rows = fields.get(family)
        if not isinstance(rows, dict) or not rows:
            raise ValueError(f"decision_fields.{family} must not be empty")
        for key, row in rows.items():
            if not isinstance(row, dict) or not str(row.get("label") or "").strip() or "_" in str(row.get("label")):
                raise ValueError(f"decision_fields.{family}.{key} needs a student label")
    for key, row in fields["tiers"].items():
        if not all(isinstance(row.get(name), (int, float)) for name in ("cost_multiplier", "effect_multiplier")):
            raise ValueError(f"decision_fields.tiers.{key} needs cost and effect multipliers")
    scale = fields.get("addon_scale") or {}
    if not all(isinstance(scale.get(name), int) for name in ("min", "max", "step")) or scale["min"] != 0 or scale["max"] <= 0 or scale["step"] <= 0:
        raise ValueError("decision_fields.addon_scale needs numeric min=0, max and step")
    for key, row in fields["addons"].items():
        if not str(row.get("description") or "").strip():
            raise ValueError(f"decision_fields.addons.{key} needs a description")
        if not all(isinstance(row.get(name), (int, float)) for name in ("capex", "opex")):
            raise ValueError(f"decision_fields.addons.{key} needs capex and opex")
        if not isinstance(row.get("caps"), dict) or not row["caps"]:
            raise ValueError(f"decision_fields.addons.{key} needs capability effects")
        for cap, value in row["caps"].items():
            if cap not in caps:
                raise ValueError(f"decision_fields.addons.{key} boosts unknown capability {cap}")
            if not isinstance(value, (int, float)):
                raise ValueError(f"decision_fields.addons.{key}.caps.{cap} must be numeric")
        excluded = row.get("exclude_needs", [])
        if not isinstance(excluded, list) or any(need not in needs for need in excluded):
            raise ValueError(f"decision_fields.addons.{key}.exclude_needs must list catalog needs")
        _check_bands(f"addons.{key}.levels", row.get("levels"), scale["min"] + 1, scale["max"])
    for key, row in fields["rollout_assets"].items():
        if not isinstance(row.get("cost_max"), (int, float)):
            raise ValueError(f"decision_fields.rollout_assets.{key} needs cost_max")
    training = fields.get("training")
    if not isinstance(training, dict):
        raise ValueError("decision_fields.training is required")
    for family in ("formats", "providers"):
        rows = training.get(family)
        if not isinstance(rows, dict) or not rows:
            raise ValueError(f"decision_fields.training.{family} must not be empty")
        for key, row in rows.items():
            if not isinstance(row, dict) or not str(row.get("label") or "").strip() or "_" in str(row.get("label")):
                raise ValueError(f"decision_fields.training.{family}.{key} needs a student label")
            if not all(isinstance(row.get(name), (int, float)) for name in ("cost_multiplier", "effect_multiplier")):
                raise ValueError(f"decision_fields.training.{family}.{key} needs cost and effect multipliers")
    base = training.get("baseline")
    if not isinstance(base, dict) or base.get("format") not in training["formats"] or base.get("provider") not in training["providers"]:
        raise ValueError("decision_fields.training.baseline must name a valid format and provider")
    if not all(isinstance(base.get(name), (int, float)) for name in ("hours", "practice", "coach")):
        raise ValueError("decision_fields.training.baseline needs hours, practice and coach")
    if not isinstance(training.get("existing_per_user"), (int, float)):
        raise ValueError("decision_fields.training.existing_per_user must be numeric")
    for name in ("hours_min", "hours_max", "practice_min", "practice_max", "coach_min", "coach_max",
                 "effect_min", "effect_cap", "cost_min", "cost_cap"):
        if not isinstance(training.get(name), (int, float)):
            raise ValueError(f"decision_fields.training.{name} must be numeric")
    weights = training.get("weights")
    for name in ("hours_effect", "practice_effect", "coach_effect", "hours_cost", "practice_cost", "coach_cost"):
        if not isinstance((weights or {}).get(name), (int, float)):
            raise ValueError(f"decision_fields.training.weights.{name} must be numeric")
    levels = training.get("levels") or {}
    for axis in ("hours", "practice", "coach"):
        _check_bands(f"training.levels.{axis}", levels.get(axis), int(training[f"{axis}_min"]), int(training[f"{axis}_max"]))
    effects = fields.get("rollout_effects")
    if not isinstance(effects, dict) or not effects:
        raise ValueError("decision_fields.rollout_effects must not be empty")
    for key, value in effects.items():
        if not isinstance(value, (int, float)):
            raise ValueError(f"decision_fields.rollout_effects.{key} must be numeric")

def _check_ch2(c: dict[str, Any]) -> None:
    """Validate optional pack 0.8.0 system-role, DSS/ESS and visual-analytics content."""
    block = c.get("system_types")
    if block is None:
        return
    if not isinstance(block, dict):
        raise ValueError("system_types must be an object")
    if not str(block.get("intro") or "").strip():
        raise ValueError("system_types.intro is required")
    roles = block.get("roles")
    required_roles = {"tps", "mis", "dss", "ess", "kms"}
    if not isinstance(roles, dict) or set(roles) != required_roles:
        raise ValueError(f"system_types.roles must contain exactly {sorted(required_roles)}")
    for key, row in roles.items():
        if not isinstance(row, dict):
            raise ValueError(f"system_types.roles.{key} must be an object")
        for field in ("label", "name", "description", "effect"):
            if not str(row.get(field) or "").strip():
                raise ValueError(f"system_types.roles.{key}.{field} is required")
    options = c.get("options") or {}
    caps = {cap for option in options.values() for cap in (option.get("caps") or {})}
    for key, option in options.items():
        if "system_roles" not in option:
            raise ValueError(f"option {key} needs authored system_roles")
        assigned = option.get("system_roles")
        if not isinstance(assigned, list) or any(role not in required_roles for role in assigned):
            raise ValueError(f"option {key} system_roles must list valid roles")

    def check_prereqs(cfg: dict[str, Any], required: set[str], label: str) -> None:
        rows = cfg.get("prerequisites")
        if not isinstance(rows, list) or not rows:
            raise ValueError(f"system_types.{label}.prerequisites must not be empty")
        keys = set()
        for row in rows:
            if not isinstance(row, dict) or not str(row.get("label") or "").strip() or not str(row.get("detail") or "").strip():
                raise ValueError(f"system_types.{label} prerequisite needs a label and detail")
            keys.add(row.get("key"))
        if not required <= keys:
            raise ValueError(f"system_types.{label}.prerequisites missing {sorted(required - keys)}")

    dss = block.get("dss")
    if not isinstance(dss, dict) or not str(dss.get("label") or "").strip():
        raise ValueError("system_types.dss needs a label")
    for field in ("data_foundation", "integration_foundation", "analytics_options", "ai_decision_options"):
        rows = dss.get(field)
        if not isinstance(rows, list) or not rows or any(name not in options for name in rows):
            raise ValueError(f"system_types.dss.{field} must name options")
    for field in ("analytics_caps", "ai_decision_caps"):
        rows = dss.get(field)
        if not isinstance(rows, list) or not rows or any(not isinstance(name, str) or not name for name in rows):
            raise ValueError(f"system_types.dss.{field} must list capability names")
    addon = dss.get("ai_addon")
    if not isinstance(addon, dict) or not str(addon.get("key") or "").strip():
        raise ValueError("system_types.dss.ai_addon needs a key")
    if isinstance(addon.get("threshold"), bool) or not isinstance(addon.get("threshold"), (int, float)) or not 0 <= addon["threshold"] <= 100:
        raise ValueError("system_types.dss.ai_addon.threshold must be between 0 and 100")
    for field in ("pass_level",):
        value = dss.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise ValueError(f"system_types.dss.{field} must be between 0 and 1")
    derived = dss.get("derived_cap")
    if not isinstance(derived, dict) or derived.get("key") not in caps or not 0 <= float(derived.get("level") or 0) <= 1:
        raise ValueError("system_types.dss.derived_cap must name a capability with a level between 0 and 1")
    for field in ("active_text", "locked_text"):
        if not str(dss.get(field) or "").strip():
            raise ValueError(f"system_types.dss.{field} is required")
    check_prereqs(dss, {"data_foundation", "integration_foundation", "analytics", "ai"}, "dss")

    ess = block.get("ess")
    if not isinstance(ess, dict) or not str(ess.get("label") or "").strip():
        raise ValueError("system_types.ess needs a label")
    for field in ("presentation_options",):
        rows = ess.get(field)
        if not isinstance(rows, list) or not rows or any(name not in options for name in rows):
            raise ValueError(f"system_types.ess.{field} must name options")
    if ess.get("executive_option") not in options:
        raise ValueError("system_types.ess.executive_option must name an option")
    for field in ("portal_addon", "security_addon"):
        row = ess.get(field)
        if not isinstance(row, dict) or not str(row.get("key") or "").strip():
            raise ValueError(f"system_types.ess.{field} needs a key")
        if isinstance(row.get("threshold"), bool) or not isinstance(row.get("threshold"), (int, float)) or not 0 <= row["threshold"] <= 100:
            raise ValueError(f"system_types.ess.{field}.threshold must be between 0 and 100")
    value = ess.get("sponsor_threshold")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 100:
        raise ValueError("system_types.ess.sponsor_threshold must be between 0 and 100")
    if isinstance(ess.get("pass_level"), bool) or not isinstance(ess.get("pass_level"), (int, float)) or not 0 <= ess["pass_level"] <= 1:
        raise ValueError("system_types.ess.pass_level must be between 0 and 1")
    derived = ess.get("derived_cap")
    if not isinstance(derived, dict) or derived.get("key") not in caps or not 0 <= float(derived.get("level") or 0) <= 1:
        raise ValueError("system_types.ess.derived_cap must name a capability with a level between 0 and 1")
    for field in ("active_text", "locked_text"):
        if not str(ess.get(field) or "").strip():
            raise ValueError(f"system_types.ess.{field} is required")
    check_prereqs(ess, {"foundation", "presentation", "portal", "security", "support"}, "ess")
    tags = block.get("role_tag_text")
    if not isinstance(tags, dict) or not all(str(tags.get(name) or "").strip() for name in ("dss_enabled", "ess_enabled")):
        raise ValueError("system_types.role_tag_text needs dss_enabled and ess_enabled")
    if "visual_analytics" not in caps:
        raise ValueError("system_types needs an option providing visual_analytics")
    wired = {ref for rule in (c.get("kpis") or {}).get("rules", {}).values() for ref in (rule.get("weights") or {}) if not ref.startswith("@")}
    if "visual_analytics" not in wired:
        raise ValueError("visual_analytics must be wired into KPI rules")


def _check_ch9(c: dict[str, Any]) -> None:
    """Validate optional pack 0.8.0 Bullwhip Index and CRM role content."""
    bull = c.get("bullwhip")
    crm = c.get("crm")
    if bull is None and crm is None:
        return
    options = c.get("options") or {}
    if bull is not None:
        if not isinstance(bull, dict):
            raise ValueError("bullwhip must be an object")
        kpi = bull.get("kpi")
        if not isinstance(kpi, str) or not kpi.strip():
            raise ValueError("bullwhip.kpi is required")
        if kpi in (c.get("scoring") or {}).get("kpis", {}) or kpi in (c.get("kpis") or {}).get("rules", {}):
            raise ValueError("bullwhip KPI must be a supporting diagnostic, not a balanced-scorecard KPI")
        for field in ("baseline", "raw_cap", "damp_cap"):
            value = bull.get(field)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"bullwhip.{field} must be numeric")
        if bull["raw_cap"] <= 0 or not 0 <= bull["damp_cap"] <= 1:
            raise ValueError("bullwhip raw_cap must be positive and damp_cap must be between 0 and 1")
        weights = bull.get("damp_weights")
        if not isinstance(weights, dict) or not weights or any(
            isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 for value in weights.values()
        ):
            raise ValueError("bullwhip.damp_weights must map components to non-negative numbers")
        policy = bull.get("policy")
        if not isinstance(policy, dict) or not str(policy.get("label") or "").strip() or not str(policy.get("intro") or "").strip():
            raise ValueError("bullwhip.policy needs a label and intro")
        rows = policy.get("options")
        if not isinstance(rows, dict) or not rows:
            raise ValueError("bullwhip.policy.options must not be empty")
        if policy.get("default") not in rows:
            raise ValueError("bullwhip.policy.default must be an option")
        for key, row in rows.items():
            if not isinstance(row, dict) or not str(row.get("label") or "").strip() or not str(row.get("description") or "").strip():
                raise ValueError(f"bullwhip policy option {key} needs a label and description")
            if isinstance(row.get("cost"), bool) or not isinstance(row.get("cost"), (int, float)) or row["cost"] < 0:
                raise ValueError(f"bullwhip policy option {key} cost must be non-negative")
            if not isinstance(row.get("effects_enabled"), bool):
                raise ValueError(f"bullwhip policy option {key} effects_enabled must be true or false")
            for numeric in ("damp_bonus", "visibility_bonus", "supplier_collaboration_bonus"):
                value = row.get(numeric, 0.0)
                if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                    raise ValueError(f"bullwhip policy option {key} {numeric} must be non-negative")
            for list_field in ("requires_any_live", "requires_all_live"):
                names = row.get(list_field, [])
                if not isinstance(names, list) or any(name not in options for name in names):
                    raise ValueError(f"bullwhip policy option {key} {list_field} must name options")
                if names and not str(row.get("requires_text") or "").strip():
                    raise ValueError(f"bullwhip policy option {key} needs requires_text")
        effects = bull.get("effects")
        if not isinstance(effects, dict):
            raise ValueError("bullwhip.effects is required")
        threshold = effects.get("threshold")
        scale = effects.get("scale")
        if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or threshold < 0:
            raise ValueError("bullwhip.effects.threshold must be non-negative")
        if isinstance(scale, bool) or not isinstance(scale, (int, float)) or scale <= 0:
            raise ValueError("bullwhip.effects.scale must be positive")
        for field in ("supplier_stability_penalty", "supplier_floor", "forecast_penalty", "buffer_share", "buffer_cap", "staff_turnover_coefficient"):
            value = effects.get(field)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                raise ValueError(f"bullwhip.effects.{field} must be non-negative")
        for field in ("components", "texts"):
            block_value = bull.get(field)
            if not isinstance(block_value, dict) or not block_value or any(not str(v).strip() for v in block_value.values()):
                raise ValueError(f"bullwhip.{field} must be a non-empty string map")
        if bull.get("kpi") != "K23_bullwhip":
            raise ValueError("bullwhip.kpi must be K23_bullwhip")
        if (c.get("display") or {}).get("measures", {}).get("K23_bullwhip") is None:
            raise ValueError("display.measures.K23_bullwhip is required with bullwhip")
    if crm is not None:
        if not isinstance(crm, dict) or not str(crm.get("intro") or "").strip():
            raise ValueError("crm.intro is required")
        op = crm.get("operational")
        if not isinstance(op, dict) or not str(op.get("label") or "").strip() or not isinstance(op.get("caps"), dict) or not op["caps"]:
            raise ValueError("crm.operational needs a label and capability map")
        for field in ("active_note", "inactive_note"):
            if not str(op.get(field) or "").strip():
                raise ValueError(f"crm.operational.{field} is required")
        if not isinstance(op.get("pass_level"), (int, float)) or not 0 <= op["pass_level"] <= 1:
            raise ValueError("crm.operational.pass_level must be between 0 and 1")
        if not isinstance(op.get("effects"), list) or not op["effects"]:
            raise ValueError("crm.operational.effects must not be empty")
        an = crm.get("analytical")
        if not isinstance(an, dict) or not str(an.get("label") or "").strip():
            raise ValueError("crm.analytical needs a label")
        for field in ("max_customer_error", "pass_level"):
            if isinstance(an.get(field), bool) or not isinstance(an.get(field), (int, float)) or not 0 <= an[field] <= 1:
                raise ValueError(f"crm.analytical.{field} must be between 0 and 1")
        for field in ("data_stores", "analytics_caps", "insight_caps", "prerequisites"):
            if not isinstance(an.get(field), list) or not an[field]:
                raise ValueError(f"crm.analytical.{field} must not be empty")
        if any(name not in options for name in an["data_stores"]):
            raise ValueError("crm.analytical.data_stores must name options")
        prereq_keys = {row.get("key") for row in an["prerequisites"] if isinstance(row, dict)}
        if not {"customer_data", "data_store", "analytics", "insight"} <= prereq_keys:
            raise ValueError("crm.analytical.prerequisites must cover customer_data, data_store, analytics and insight")
        for row in an["prerequisites"]:
            if not isinstance(row, dict) or not str(row.get("label") or "").strip() or not str(row.get("detail") or "").strip():
                raise ValueError("crm.analytical prerequisite needs a label and detail")
        for field in ("active_note", "locked_note", "no_double_count_note"):
            if not str(an.get(field) or "").strip():
                raise ValueError(f"crm.analytical.{field} is required")
        tags = crm.get("role_tags")
        if not isinstance(tags, dict) or any(key not in options for key in tags) or any(
            not isinstance(values, list) or not values or any(not str(value).strip() for value in values)
            for values in tags.values()
        ):
            raise ValueError("crm.role_tags must map known options to label lists")


def _check_governance(c: dict[str, Any]) -> None:
    """Validate the optional pack 0.8.0 governance policy, audit and file-silo content."""
    block = c.get("governance")
    if block is None:
        return
    if not isinstance(block, dict):
        raise ValueError("governance must be an object")
    if not str(block.get("intro") or "").strip():
        raise ValueError("governance.intro is required")
    fields = block.get("fields")
    required_fields = {"ownership", "access", "quality_gate", "retention", "audit_cadence"}
    if not isinstance(fields, dict) or set(fields) != required_fields:
        raise ValueError(f"governance.fields must contain exactly {sorted(required_fields)}")
    defaults = block.get("defaults")
    if not isinstance(defaults, dict) or set(defaults) != required_fields:
        raise ValueError("governance.defaults must contain every policy field")
    options = c.get("options") or {}
    entities = set(c["data"]["entities"])
    for key, spec in fields.items():
        if not isinstance(spec, dict) or not str(spec.get("label") or "").strip() or not str(spec.get("help") or "").strip():
            raise ValueError(f"governance.fields.{key} needs a label and help text")
        rows = spec.get("options")
        if not isinstance(rows, dict) or not rows:
            raise ValueError(f"governance.fields.{key}.options must not be empty")
        for option_key, row in rows.items():
            if not isinstance(row, dict) or not str(row.get("label") or "").strip() or not str(row.get("description") or "").strip():
                raise ValueError(f"governance option {key}.{option_key} needs a label and description")
            cost = row.get("cost")
            if isinstance(cost, bool) or not isinstance(cost, (int, float)) or cost < 0:
                raise ValueError(f"governance option {key}.{option_key} cost must be non-negative")
            for numeric in ("drift_multiplier", "cleanse_factor"):
                if numeric in row and (isinstance(row[numeric], bool) or not isinstance(row[numeric], (int, float)) or not 0 <= row[numeric] <= 1):
                    raise ValueError(f"governance option {key}.{option_key} {numeric} must be between 0 and 1")
            requires = row.get("requires")
            if requires is not None:
                if not isinstance(requires, list) or any(req not in options for req in requires):
                    raise ValueError(f"governance option {key}.{option_key} requires unknown options")
            if key == "audit_cadence":
                coverage = row.get("coverage")
                if coverage not in {"none", "sample", "all"}:
                    raise ValueError(f"audit cadence {option_key} coverage must be none, sample or all")
                if coverage == "sample":
                    sample = row.get("sample_entities")
                    if not isinstance(sample, list) or not sample or set(sample) - entities:
                        raise ValueError(f"audit cadence {option_key} sample_entities must name data entities")
                    if not isinstance(row.get("confidence"), (int, float)) or not 0 < row["confidence"] <= 1:
                        raise ValueError(f"audit cadence {option_key} confidence must be between 0 and 1")
        if defaults.get(key) not in rows:
            raise ValueError(f"governance.defaults.{key} is not an option in that field")
    audit = block.get("audit")
    if not isinstance(audit, dict):
        raise ValueError("governance.audit is required")
    threshold = audit.get("issue_threshold")
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not 0 <= threshold <= 1:
        raise ValueError("governance.audit.issue_threshold must be between 0 and 1")
    multipliers = audit.get("dimension_multipliers")
    if not isinstance(multipliers, dict) or not all(k in multipliers for k in ("completeness", "accuracy", "uniqueness")):
        raise ValueError("governance.audit.dimension_multipliers needs completeness, accuracy and uniqueness")
    for name, value in multipliers.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise ValueError(f"governance.audit.dimension_multipliers.{name} must be between 0 and 1")
    labels = audit.get("dimension_labels")
    if not isinstance(labels, dict) or not all(str(labels.get(name) or "").strip() for name in ("completeness", "accuracy", "uniqueness")):
        raise ValueError("governance.audit.dimension_labels needs all three labels")
    for name in ("no_report_text", "first_audit_text", "no_change_text"):
        if not str(audit.get(name) or "").strip():
            raise ValueError(f"governance.audit.{name} is required")
    remediation = audit.get("remediation")
    if not isinstance(remediation, dict) or set(remediation) != entities or any(not str(value).strip() for value in remediation.values()):
        raise ValueError("governance.audit.remediation must give a suggestion for every data entity")
    silo = block.get("file_silo")
    if not isinstance(silo, dict) or not str(silo.get("heading") or "").strip() or not str(silo.get("intro") or "").strip():
        raise ValueError("governance.file_silo needs a heading and intro")
    status_labels = silo.get("status_labels")
    if not isinstance(status_labels, dict) or not all(str(status_labels.get(name) or "").strip() for name in ("open", "reducing", "resolved")):
        raise ValueError("governance.file_silo.status_labels needs open, reducing and resolved")
    items = silo.get("items")
    required_items = {"data_redundancy", "program_data_dependence", "inflexibility", "poor_security", "no_sharing"}
    if not isinstance(items, dict) or not required_items <= set(items):
        raise ValueError("governance.file_silo.items is missing a required diagnostic")
    for key, item in items.items():
        if not isinstance(item, dict) or not str(item.get("label") or "").strip() or not str(item.get("fix") or "").strip():
            raise ValueError(f"file_silo item {key} needs a label and fix")
        if not any(str(item.get(field) or "").strip() for field in ("evidence", "evidence_none", "evidence_live", "evidence_planned")):
            raise ValueError(f"file_silo item {key} needs evidence text")


def _check_objectives(c: dict[str, Any]) -> None:
    """Validate the optional pack 0.8.0 IS objectives layer and option gates."""
    block = c.get("objectives")
    options = c.get("options") or {}
    if block is None:
        for key, option in options.items():
            if option.get("objective_gate") or option.get("objective_fit"):
                raise ValueError(f"option {key} has objective rules but the pack has no objectives block")
        return
    if not isinstance(block, dict):
        raise ValueError("objectives must be an object")
    rows = block.get("selectable")
    if not isinstance(rows, list) or not rows:
        raise ValueError("objectives.selectable must not be empty")
    keys: list[str] = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("objectives.selectable entries must be objects")
        key = row.get("key")
        if not isinstance(key, str) or not key or "_" in str(row.get("label") or ""):
            raise ValueError("each selectable objective needs a key and a student label")
        for field in ("label", "textbook", "why", "focus"):
            if not str(row.get(field) or "").strip():
                raise ValueError(f"objective {key} needs {field}")
        keys.append(key)
    if len(keys) != len(set(keys)):
        raise ValueError("objective keys must be unique")
    if not str(block.get("intro") or "").strip():
        raise ValueError("objectives.intro is required")
    rules = block.get("rules")
    if not isinstance(rules, dict):
        raise ValueError("objectives.rules is required")
    for name in ("min_selected", "max_selected", "free_until_round", "change_until_round", "lock_round", "disruption_rounds"):
        if type(rules.get(name)) is not int:
            raise ValueError(f"objectives.rules.{name} must be an integer")
    for name in ("change_cost", "alignment_bonus", "alignment_cap", "leader_at", "contender_at", "solo_margin_target"):
        if isinstance(rules.get(name), bool) or not isinstance(rules.get(name), (int, float)):
            raise ValueError(f"objectives.rules.{name} must be numeric")
    if rules["min_selected"] < 1 or rules["max_selected"] < rules["min_selected"]:
        raise ValueError("objectives.rules selection bounds are invalid")
    if not 0 <= rules["free_until_round"] < rules["change_until_round"] < rules["lock_round"]:
        raise ValueError("objectives.rules round windows must increase")
    if rules["change_cost"] < 0 or rules["alignment_bonus"] < 0 or rules["alignment_cap"] < 0 or rules["disruption_rounds"] < 1:
        raise ValueError("objectives.rules numeric settings are out of range")
    if not 0 <= rules["contender_at"] <= rules["leader_at"] <= 1:
        raise ValueError("objectives.rules percentile thresholds are out of range")
    survival = block.get("survival")
    if not isinstance(survival, dict) or not str(survival.get("label") or "").strip() or not str(survival.get("summary") or "").strip():
        raise ValueError("objectives.survival needs a label and summary")
    if not isinstance(survival.get("obligations"), list) or not survival["obligations"] or any(not str(x).strip() for x in survival["obligations"]):
        raise ValueError("objectives.survival.obligations must be a non-empty list")
    derived = block.get("competitive_advantage")
    if not isinstance(derived, dict):
        raise ValueError("objectives.competitive_advantage is required")
    for field in ("label", "textbook", "summary", "question", "no_result_text"):
        if not str(derived.get(field) or "").strip():
            raise ValueError(f"objectives.competitive_advantage.{field} is required")
    if not isinstance(derived.get("summary_text"), dict) or not all(str(derived["summary_text"].get(basis) or "").strip() for basis in ("peers", "solo")):
        raise ValueError("objectives.competitive_advantage.summary_text needs peers and solo")
    if not isinstance(derived.get("levels"), dict) or not all(str(derived["levels"].get(level) or "").strip() for level in ("leader", "contender", "follower")):
        raise ValueError("objectives.competitive_advantage.levels needs leader, contender and follower")
    known = set(keys)
    seen_gate: set[str] = set()
    for key, option in options.items():
        gate = option.get("objective_gate")
        if gate is not None:
            if not isinstance(gate, dict) or not any(isinstance(gate.get(k), list) and gate.get(k) for k in ("any_of", "all_of")):
                raise ValueError(f"option {key} objective_gate needs any_of or all_of")
            for family in ("any_of", "all_of"):
                group = gate.get(family) or []
                if not isinstance(group, list) or any(item not in known for item in group):
                    raise ValueError(f"option {key} objective_gate.{family} names an unknown objective")
                seen_gate.update(group)
        fit = option.get("objective_fit")
        if fit is not None:
            if not isinstance(fit, dict) or not fit:
                raise ValueError(f"option {key} objective_fit must be a non-empty mapping")
            for objective_key, value in fit.items():
                if objective_key not in known:
                    raise ValueError(f"option {key} objective_fit names unknown objective {objective_key}")
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
                    raise ValueError(f"option {key} objective_fit.{objective_key} must be between 0 and 1")
    if seen_gate != known:
        raise ValueError(f"every selectable objective needs at least one gated specialized system; missing {sorted(known - seen_gate)}")


def _check_display(c: dict[str, Any]) -> None:
    """The decision screens print the pack's words. Refuse a pack that would show a raw key."""
    display = c.get("display")
    if not isinstance(display, dict):
        raise ValueError("transformation content needs a display block for the decision screens")
    needs = display.get("needs")
    if not isinstance(needs, list) or not needs:
        raise ValueError("display.needs must list each catalog need")
    ids = [item.get("id") for item in needs]
    if len(ids) != len(set(ids)) or any(not isinstance(item.get("name"), str) or not item["name"].strip() for item in needs):
        raise ValueError("each catalog need needs one id and a student name")
    named = {item["id"]: item["name"] for item in needs}
    if c["scoring"]["needs"] != len(needs):
        raise ValueError("scoring.needs must equal the number of catalog needs")
    asset_classes = display.get("asset_classes") or {}
    if not isinstance(asset_classes, dict) or not asset_classes:
        raise ValueError("display.asset_classes must name the catalog asset classes")
    for key, option in c["options"].items():
        if option.get("need") not in named:
            raise ValueError(f"option {key} need is not in display.needs")
        if option.get("asset_class") not in asset_classes:
            raise ValueError(f"option {key} asset_class is not in display.asset_classes")
        if option.get("category") is not None and (not isinstance(option["category"], str) or not option["category"].strip()):
            raise ValueError(f"option {key} category must be a student label")
        name = option.get("name")
        if not isinstance(name, str) or not name.strip() or "_" in name or name == key:
            raise ValueError(f"option {key} needs a student name")
        if option["kind"] not in display.get("kinds", {}):
            raise ValueError(f"option {key} kind has no student word")
        if option["risk"] not in display.get("risks", {}):
            raise ValueError(f"option {key} risk has no student word")
    for asset in (c.get("baseline") or {}).get("assets") or []:
        if asset.get("asset_class") not in asset_classes:
            raise ValueError(f"baseline asset {asset.get('key')} asset_class is not in display.asset_classes")
        for unit in asset.get("training_units") or []:
            if unit not in c["units"]:
                raise ValueError(f"baseline asset {asset.get('key')} serves unknown training unit {unit}")
    for family in ("rollout", "cutover", "hires"):
        for key, row in c[family].items():
            label = row.get("name")
            if not isinstance(label, str) or not label.strip() or "_" in label:
                raise ValueError(f"{family} {key} needs a student name")
    entities = display.get("entities") or {}
    for key in c["data"]["entities"]:
        row = entities.get(key)
        if not isinstance(row, dict) or not str(row.get("name") or "").strip() or not str(row.get("symptom") or "").strip():
            raise ValueError(f"data entity {key} needs a name and a symptom")
        if "_" in row["name"]:
            raise ValueError(f"data entity {key} name still contains a raw key")
    for key in c["scoring"]["perspectives"]:
        label = (display.get("perspectives") or {}).get(key)
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"perspective {key} needs a student name")
    measures = display.get("measures") or {}
    for key in list(c["scoring"]["kpis"]) + list(display.get("market") or []):
        row = measures.get(key)
        if not isinstance(row, dict) or not str(row.get("name") or "").strip() or row.get("format") not in _FORMATS:
            raise ValueError(f"measure {key} needs a name and a format")
        if row["format"] == "quantity" and not str(row.get("unit") or "").strip():
            raise ValueError(f"measure {key} needs a unit")
        if "_" in row["name"]:
            raise ValueError(f"measure {key} name still contains a raw key")
    for key in ("legacy", "cloud", "onprem", "hybrid"):
        if not str((display.get("platforms") or {}).get(key) or "").strip():
            raise ValueError(f"platform {key} needs a student name")
    rivals = display.get("rival_companies")
    incumbents = display.get("incumbents")
    if not isinstance(rivals, list) or len(rivals) < 10 or any(not isinstance(name, str) or not name.strip() for name in rivals) or len(set(rivals)) != len(rivals):
        raise ValueError("display.rival_companies must list at least ten distinct fictional company names")
    if not isinstance(incumbents, list) or len(incumbents) != 2 or any(not isinstance(name, str) or not name.strip() for name in incumbents):
        raise ValueError("display.incumbents must name the two non-player market leaders")
    if set(rivals) & set(incumbents):
        raise ValueError("a rival company cannot also be a non-player incumbent")
    if not str(display.get("industry_label") or "").strip():
        raise ValueError("display.industry_label is required")
    notes = display.get("strategy_notes")
    if not isinstance(notes, dict) or not notes:
        raise ValueError("display.strategy_notes must describe each strategy for the Strategy screen")
    for key, note in notes.items():
        if not isinstance(note, dict) or not str(note.get("summary") or "").strip():
            raise ValueError(f"display.strategy_notes.{key} needs a summary")
        focus = note.get("focus")
        if not isinstance(focus, list) or not focus:
            raise ValueError(f"display.strategy_notes.{key} needs at least one focus KPI")
        for kpi in focus:
            if kpi not in c["scoring"]["kpis"]:
                raise ValueError(f"display.strategy_notes.{key} names an unknown KPI: {kpi}")
    unit_codes = display.get("unit_codes")
    if not isinstance(unit_codes, dict) or any(key not in unit_codes for key in c["units"]):
        raise ValueError("display.unit_codes must give a short code for every unit")
    kpi_units = display.get("kpi_units")
    if not isinstance(kpi_units, dict):
        raise ValueError("display.kpi_units must map each scorecard KPI to a unit")
    for key in c["scoring"]["kpis"]:
        if kpi_units.get(key) not in c["units"]:
            raise ValueError(f"display.kpi_units needs a valid unit for {key}")
    for key, unit in kpi_units.items():
        if key not in c["scoring"]["kpis"]:
            raise ValueError(f"display.kpi_units names an unknown KPI: {key}")
        if unit not in c["units"]:
            raise ValueError(f"display.kpi_units maps {key} to an unknown unit: {unit}")
    baseline = c.get("baseline")
    if not isinstance(baseline, dict):
        raise ValueError("transformation content needs a baseline block for the starting estate")
    for field in ("headline", "platform_note"):
        if not str(baseline.get(field) or "").strip():
            raise ValueError(f"baseline.{field} is required")
    if not isinstance(baseline.get("summary"), list) or not baseline["summary"] or any(not isinstance(line, str) or not line.strip() for line in baseline["summary"]):
        raise ValueError("baseline.summary must list the starting company facts")
    assets = baseline.get("assets")
    if not isinstance(assets, list) or not assets:
        raise ValueError("baseline.assets must list the inherited estate")
    for item in assets:
        for field in ("key", "name", "category", "vendor", "used_for", "implemented", "rating"):
            if not str(item.get(field) or "").strip():
                raise ValueError(f"baseline asset {item.get('key') or '?'} needs {field}")
        if "_" in item["name"]:
            raise ValueError(f"baseline asset {item['key']} name still contains a raw key")
    for unit, row in c["units"].items():
        if int(row.get("headcount") or 0) < int(row.get("pool") or 0):
            raise ValueError(f"unit {unit} needs a headcount at least as large as its system-user pool")


@dataclass
class Team:
    """One team's model state. Mirrors market_model.new_team."""

    name: str
    golive: dict[str, int] = field(default_factory=dict)
    promised: dict[str, int] = field(default_factory=dict)
    buy: dict[str, dict] = field(default_factory=dict)
    adopt: dict[str, float] = field(default_factory=dict)
    err: dict[str, float] = field(default_factory=dict)
    governed: set[str] = field(default_factory=set)
    cleansing: set[str] = field(default_factory=set)
    audited: set[str] = field(default_factory=set)
    hires: dict[str, int] = field(default_factory=dict)
    existing_training: dict[str, dict] = field(default_factory=dict)
    platform: str = "legacy"
    platform_pending: tuple[str, int] | None = None
    budget_left: float = 0.0
    spend: float = 0.0
    spend_lines: dict[str, float] = field(default_factory=dict)
    pending_capex: list[list] = field(default_factory=list)
    inv: float = 0.0
    last_demand: float = 0.0
    fill: float = 1.0
    rev: float = 0.0
    gm: float = 0.0
    op: float = 0.0
    churn_prev: float = 0.0
    last_order: float = 0.0
    rows: list[tuple] = field(default_factory=list)
    kpi_hist: list[dict] = field(default_factory=list)
    E: dict[str, float] = field(default_factory=dict)
    objectives: list[str] = field(default_factory=list)
    objective_changes: int = 0
    objective_disruption_until: int = 0
    governance: dict[str, str] = field(default_factory=dict)
    audit_history: list[dict] = field(default_factory=list)
    supply_chain_policy: str = "none"
    bullwhip_prev: float = 1.0
    demand_history: list[float] = field(default_factory=list)
    order_history: list[float] = field(default_factory=list)
    request_responses: dict[str, dict] = field(default_factory=dict)
    response_effects: dict = field(default_factory=dict)
    programs: list[dict] = field(default_factory=list)
    lab: dict[str, dict] = field(default_factory=dict)
    challenge_responses: dict[str, dict] = field(default_factory=dict)
    challenge_effects: dict = field(default_factory=dict)


def new_team(c: dict[str, Any], name: str) -> Team:
    m = c["market"]
    opening_yield = c["kpis"]["rules"]["K11_yield"]["base"]
    return Team(name=name, err=dict(c["data"]["entities"]), last_demand=m["team_base_mwh"],
                churn_prev=m["churn_base"], last_order=m["team_base_mwh"] / opening_yield)


def _spend(team: Team, line: str, amount: float) -> None:
    team.spend += amount
    team.budget_left -= amount
    team.spend_lines[line] = team.spend_lines.get(line, 0.0) + amount


def unlock_ok(c: dict[str, Any], key: str, team: Team, t: int) -> tuple[bool, str]:
    gate = option_gate(c, key)
    if gate is not None and not gate_ok(gate, getattr(team, "objectives", []) or []):
        return False, gate_why(c, gate)
    rule = c["unlocks"].get(key)
    if rule is None:
        return True, ""
    live = lambda k: team.golive.get(k, 99) <= t  # noqa: E731
    ok = all(any(live(k) for k in group) for group in rule["requires"])
    ok = ok and all(team.err[e] <= ceiling for e, ceiling in rule["max_error"].items())
    return ok, rule["why"]


def _pool(c: dict[str, Any], units: list[str]) -> float:
    return sum(c["units"][u]["pool"] for u in units)


def delivery_lead(c: dict[str, Any], key: str, hires: dict[str, int]) -> tuple[int, int, list[str]]:
    """Catalog lead, lead after a skill slip, and the hire keys still missing (§8.4).

    The promised date uses the catalog lead. A risky option (risk H, or risk M and build)
    slips when a required skill is missing: build or hybrid needs a developer, and hybrid
    or risk H needs an integration specialist. The missing list is empty when nothing slips.
    """
    option = c["options"][key]
    risk = c["delivery_risk"]
    lead = int(option["lead"])
    risky = option["risk"] == "H" or (option["risk"] == "M" and option["kind"] == "build")
    missing: list[str] = []
    if option["kind"] != "buy" and hires.get(risk["developer_hire"], 0) < 1:
        missing.append(risk["developer_hire"])
    if (option["kind"] == "hybrid" or option["risk"] == "H") and hires.get(risk["integration_hire"], 0) < 1:
        missing.append(risk["integration_hire"])
    if not risky:
        missing = []
    extra = int(risk["slip_rounds"]) if missing else 0
    return lead, lead + extra, missing


def _decision_fields(c: dict[str, Any]) -> dict[str, Any]:
    return c.get("decision_fields") or {}


def _tier_row(c: dict[str, Any], decision: dict) -> dict[str, float]:
    fields = _decision_fields(c)
    tiers = fields.get("tiers") or {}
    row = tiers.get(decision.get("tier") or "standard") or {}
    return {"cost_multiplier": float(row.get("cost_multiplier", 1.0)),
            "effect_multiplier": float(row.get("effect_multiplier", 1.0))}


def _addon_rows(c: dict[str, Any], decision: dict):
    """Yield (addon row, level share 0..1) for the component's applicable add-ons."""
    fields = _decision_fields(c)
    selected = decision.get("addons") or {}
    if not isinstance(selected, dict):
        return
    option_key = decision.get("buy") or decision.get("option") or ""
    option = (c.get("options") or {}).get(option_key) or {}
    need = option.get("need")
    for key, level in selected.items():
        row = (fields.get("addons") or {}).get(key)
        if not row:
            continue
        if need in (row.get("exclude_needs") or []):
            continue
        try:
            value = float(level)
        except (TypeError, ValueError):
            continue
        share = max(0.0, min(100.0, value)) / 100.0
        if share > 0:
            yield row, share


def _aux_costs(c: dict[str, Any], decision: dict) -> tuple[float, float]:
    """Capex and per-round opex of the selected add-ons at their slider levels."""
    capex = 0.0
    opex = 0.0
    for row, share in _addon_rows(c, decision):
        capex += float(row.get("capex", 0.0)) * share
        opex += float(row.get("opex", 0.0)) * share
    return capex, opex


def _addon_cap_bonus(c: dict[str, Any], decision: dict) -> dict[str, float]:
    bonus: dict[str, float] = {}
    for row, share in _addon_rows(c, decision):
        for cap, value in (row.get("caps") or {}).items():
            bonus[cap] = bonus.get(cap, 0.0) + float(value) * share
    return bonus


def _training_profile(c: dict[str, Any], decision: dict) -> tuple[float, float]:
    """Return (cost_multiplier, effect_multiplier) for a training program; (1, 1) when absent."""
    names = ("training_format", "training_provider", "training_hours", "training_practice", "training_coach")
    if not any(name in decision for name in names):
        return 1.0, 1.0
    fields = _decision_fields(c).get("training") or {}
    if not fields:
        return 1.0, 1.0
    base = fields["baseline"]
    fmt = fields["formats"][decision.get("training_format", base["format"])]
    provider = fields["providers"][decision.get("training_provider", base["provider"])]
    hours = decision.get("training_hours", base["hours"])
    practice = decision.get("training_practice", base["practice"])
    coach = decision.get("training_coach", base["coach"])
    weights = fields["weights"]
    depth_effect = (1.0 + weights["hours_effect"] * (hours - base["hours"])
                    + weights["practice_effect"] * (practice - base["practice"])
                    + weights["coach_effect"] * (coach - base["coach"]))
    depth_cost = (1.0 + weights["hours_cost"] * (hours - base["hours"])
                  + weights["practice_cost"] * (practice - base["practice"])
                  + weights["coach_cost"] * (coach - base["coach"]))
    effect = float(fmt["effect_multiplier"]) * float(provider["effect_multiplier"]) * depth_effect
    cost = float(fmt["cost_multiplier"]) * float(provider["cost_multiplier"]) * depth_cost
    effect = max(fields["effect_min"], min(fields["effect_cap"], effect))
    cost = max(fields["cost_min"], min(fields["cost_cap"], cost))
    return cost, effect


def _effective_train(c: dict[str, Any], decision: dict) -> float:
    """Training share after the program's quality multiplier; raw train without fields."""
    _cost, effect = _training_profile(c, decision)
    return min(1.0, float(decision["train"]) * effect)


def _licensed_training(c: dict[str, Any]) -> bool:
    # Local import avoids a cycle through DecisionError during pack loading.
    from . import operations

    return (c.get("competition") or {}).get(operations.SETTING) == operations.CONTROL_PROFILE


def _active_training(c: dict[str, Any], team: Team, key: str) -> float:
    """Mirror competition training for the optional role and chapter previews."""
    buy = team.buy[key]
    if not _licensed_training(c):
        return _effective_train(c, buy)
    rollout = 0.0 if buy["rollout"] == "none" else _effective_train(c, buy)
    program = team.existing_training.get(key)
    return max(rollout, _effective_train(c, program) if program else 0.0)


def _existing_units(c: dict[str, Any], target: str) -> list[str]:
    """Units served by an existing/inherited system targeted by a training-only decision."""
    if target in c["options"]:
        return list(c["options"][target]["units"])
    for asset in (c.get("baseline") or {}).get("assets") or []:
        if asset.get("key") == target:
            return list(asset.get("training_units") or [])
    return []


def _existing_training_cost(c: dict[str, Any], decision: dict) -> float:
    fields = _decision_fields(c).get("training") or {}
    rate = float(fields.get("existing_per_user", 0.0))
    units = _existing_units(c, decision["existing_training"])
    if not units or not rate:
        return 0.0
    return rate * _pool(c, units) * float(decision.get("train", 0.0)) * _training_profile(c, decision)[0]


def _rollout_asset_cost(c: dict[str, Any], decision: dict) -> float:
    total = 0.0
    for key, row in (_decision_fields(c).get("rollout_assets") or {}).items():
        value = decision.get(f"rollout_{key}", 0)
        if value:
            total += float(row.get("cost_max", 0.0)) * float(value) / 100.0
    return total


def apply_decisions(c: dict[str, Any], team: Team, t: int, decisions: list[dict]) -> None:
    """Step 1. `decisions` are this round's: audit/cleanse/govern (entity), hire (kind, n),
    buy (option, rollout, train, licences, cutover), and training-only plans for existing
    inherited or previously owned systems."""
    prior_buys = set(team.buy)
    baseline_keys = {asset["key"] for asset in (c.get("baseline") or {}).get("assets") or []}
    planned_buys = {d["buy"] for d in decisions if isinstance(d, dict) and "buy" in d}
    team.budget_left += c["budget_per_round"]
    for item in list(team.pending_capex):
        key, amount, left = item
        _spend(team, f"capex {key}", amount)
        if left - 1 == 0:
            team.pending_capex.remove(item)
        else:
            item[2] = left - 1
    data = c["data"]
    objective_decisions = [d for d in decisions if "objectives" in d]
    if len(objective_decisions) > 1:
        raise DecisionError(f"{team.name} R{t}: save only one IS objectives choice each round")
    if objective_decisions:
        try:
            objective_cost = apply_objective_selection(c, team, t, objective_decisions[0]["objectives"])
        except ObjectiveError as exc:
            raise DecisionError(f"{team.name} R{t}: {exc}") from exc
        if objective_cost:
            _spend(team, "objective change", objective_cost)
    governance_decisions = [d for d in decisions if "governance" in d]
    if len(governance_decisions) > 1:
        raise DecisionError(f"{team.name} R{t}: save only one governance policy each round")
    if governance_decisions:
        try:
            apply_governance_policy(c, team, t, governance_decisions[0]["governance"])
        except GovernanceError as exc:
            raise DecisionError(f"{team.name} R{t}: {exc}") from exc
    supply_decisions = [d for d in decisions if "supply_chain" in d]
    if len(supply_decisions) > 1:
        raise DecisionError(f"{team.name} R{t}: save only one supply-chain demand-signal choice each round")
    if supply_decisions:
        try:
            ch9.apply_policy(c, team, t, supply_decisions[0]["supply_chain"])
        except Ch9Error as exc:
            raise DecisionError(f"{team.name} R{t}: {exc}") from exc
    for d in decisions:
        if "objectives" in d or "governance" in d or "supply_chain" in d:
            continue
        if "audit" in d:
            team.audited.add(d["audit"]); _spend(team, "audits", data["audit_cost"])
        if "cleanse" in d:
            team.cleansing.add(d["cleanse"])
        if "govern" in d:
            team.governed.add(d["govern"])
        if "hire" in d:
            team.hires[d["hire"]] = team.hires.get(d["hire"], 0) + d.get("n", 1)
        if "existing_training" in d:
            target = d["existing_training"]
            if target in c["options"]:
                if target not in prior_buys:
                    raise DecisionError(f"{team.name} R{t}: {target} is not an existing system to train; plan it as a new purchase instead")
            elif target not in baseline_keys:
                raise DecisionError(f"{team.name} R{t}: {target} is not an existing system in this case")
            if not _existing_units(c, target):
                raise DecisionError(f"{team.name} R{t}: {target} has no training audience")
            cost = _existing_training_cost(c, d)
            licensed = _licensed_training(c)
            if licensed and target in team.buy:
                cost *= float(team.buy[target]["licences"])
            _spend(team, f"training existing {target}", cost)
            previous = team.existing_training.get(target)
            if not licensed or not previous or _effective_train(c, d) >= _effective_train(c, previous):
                team.existing_training[target] = dict(d)
        if "buy" in d:
            key = d["buy"]; o = c["options"][key]
            ok, why = unlock_ok(c, key, team, t)
            if not ok:
                raise DecisionError(f"{team.name} R{t}: {key} not available yet: {why}")
            promised, lead, _missing = delivery_lead(c, key, team.hires)
            if programs.block(c) is not None:
                if programs.risk_slip_mitigated(c, team, t, key):
                    lead = promised
                reduction = programs.hire_lead_reduction(c, team, t)
                if reduction:
                    promised = max(1, promised - reduction)
                    lead = max(1, lead - reduction)
                    if programs.risk_slip_mitigated(c, team, t, key):
                        lead = promised
            team.promised[key] = t + promised  # the date promised before a skill slip
            capex = o["capex"] * c["cutover"][d.get("cutover")]["capex_multiplier"] if d.get("cutover") in c["cutover"] else o["capex"]
            capex *= _tier_row(c, d)["cost_multiplier"]
            aux_capex, _aux_opex = _aux_costs(c, d)
            capex += aux_capex
            n = max(1, o["lead"])
            team.pending_capex.append([key, capex / n, n])
            item = team.pending_capex[-1]
            _spend(team, f"capex {key}", item[1]); item[2] -= 1
            if item[2] == 0:
                team.pending_capex.remove(item)
            team.golive[key] = t + lead
            team.buy[key] = d
            if o.get("platform"):
                team.platform_pending = (o["platform"], t + lead)
            pool = _pool(c, o["units"])
            if _licensed_training(c):
                pool *= float(d["licences"])
            train_cost_multiplier, _train_effect = _training_profile(c, d)
            _spend(team, "training", c["rollout"][d["rollout"]]["training_per_user"] * pool * d["train"] * train_cost_multiplier)
            rollout_asset_cost = _rollout_asset_cost(c, d)
            if rollout_asset_cost:
                _spend(team, "rollout assets", rollout_asset_cost)
    governance_cost = governance_policy_cost(c, governance_policy_for_team(c, team))
    if governance_cost:
        _spend(team, "governance", governance_cost)
    supply_chain_cost = ch9.policy_cost(c, ch9.policy_for_team(c, team))
    if supply_chain_cost:
        _spend(team, "supply-chain signals", supply_chain_cost)
    for kind, n in team.hires.items():
        _spend(team, f"staff {kind}", c["hires"][kind]["cost"] * n)
    for e in team.cleansing:
        if team.err[e] > data["cleanse_stop"]:
            _spend(team, "cleansing", data["cleanse_cost"])
    for key, g in team.golive.items():
        if g <= t:
            d = team.buy[key]
            _aux_capex, aux_opex = _aux_costs(c, d)
            _spend(team, f"opex {key}", c["options"][key]["opex"] * d["licences"] * _tier_row(c, d)["cost_multiplier"] + aux_opex)
    if inbox.block(c) is not None:
        try:
            inbox.apply_responses(c, team, t, decisions, _spend)
        except InboxError as exc:
            raise DecisionError(f"{team.name} R{t}: {exc}") from exc
    program_decisions = [d for d in decisions if isinstance(d, dict) and "program" in d]
    if programs.block(c) is not None or program_decisions:
        try:
            programs.apply_decisions(c, team, t, program_decisions, planned_buys, _spend)
        except ProgramError as exc:
            raise DecisionError(f"{team.name} R{t}: {exc}") from exc
    lab_decisions = [d for d in decisions if isinstance(d, dict) and "lab" in d]
    if lab.block(c) is not None or lab_decisions:
        try:
            lab.apply_actions(c, team, t, lab_decisions, _spend)
        except LabError as exc:
            raise DecisionError(f"{team.name} R{t}: {exc}") from exc
    challenge_decisions = [d for d in decisions if isinstance(d, dict) and "challenge_response" in d]
    if challenges.block(c) is not None or challenge_decisions:
        try:
            challenges.apply_responses(c, team, t, challenge_decisions, _spend)
        except ChallengeError as exc:
            raise DecisionError(f"{team.name} R{t}: {exc}") from exc
    if team.budget_left < -1e-9:
        raise DecisionError(f"{team.name} R{t}: over budget by ${-team.budget_left:.2f}M")
    if team.platform_pending and team.platform_pending[1] <= t:
        team.platform = team.platform_pending[0]


def update_data_quality(c: dict[str, Any], team: Team, t: int) -> None:
    """Step 2: cleansing cuts errors, ungoverned entities decay, source systems cap errors."""
    data = c["data"]
    policy = governance_policy_for_team(c, team)
    drift = data["ungoverned_drift"] * governance_drift_multiplier(c, policy)
    if programs.block(c) is not None:
        drift *= programs.governance_drift_multiplier(c, team, t)
    cleanse_factor = governance_cleanse_factor(c, policy, data["cleanse_factor"])
    for e in team.err:
        if e in team.cleansing:
            team.err[e] = max(data["cleanse_floor"], team.err[e] * cleanse_factor)
        elif e not in team.governed:
            team.err[e] = min(data["error_ceiling"], team.err[e] + drift * (t > 1))
    for writer in data["source_writers"]:
        live = [k for k in writer["options"] if team.golive.get(k, 99) <= t]
        if live and team.adopt.get(live[0], 0) > writer["min_adoption"]:
            team.err[writer["entity"]] = min(team.err[writer["entity"]], writer["cap"])


def dq_factor(c: dict[str, Any], team: Team, cap: str) -> float:
    dep = c["data"]["cap_entity"].get(cap)
    if dep is None:
        return 1.0
    errs = list(team.err.values()) if dep == ["ALL"] else [team.err[e] for e in dep]
    return max(c["data"]["dq_floor"], 1 - c["data"]["dq_slope"] * sum(errs) / len(errs))


def unit_fit(c: dict[str, Any], team: Team, key: str, unit: str) -> float:
    """§8.1: the unit's 4P-weighted fit of a bought option."""
    o, d = c["options"][key], team.buy[key]
    w = c["units"][unit]["w4p"]
    product = o["fit"] if o["fit"] is not None else c["no_fit_product"]
    price = c["cutover"][d["cutover"]]["price_score"]
    place = c["place"].get(unit, c["place"]["_default"])[team.platform]
    promo = c["rollout"][d["rollout"]]["promotion"]
    return w[0] * product + w[1] * price + w[2] * place + w[3] * promo


def effective_use(c: dict[str, Any], team: Team, t: int) -> tuple[dict[str, float], float]:
    """Step 3: E per capability (max over options providing it), and average unit fit."""
    use = c["use"]
    fields = _decision_fields(c)
    effects = fields.get("rollout_effects") or {}
    assets = fields.get("rollout_assets") or {}
    E: dict[str, float] = {}
    fits: list[float] = []
    support_hours = use["support_hours_base"] + sum(per * team.hires.get(kind, 0) for kind, per in use["support_hours_per_hire"].items())
    support_need = 0.0
    live = [k for k, g in team.golive.items() if g <= t]
    # Integrator-led project teams add support capacity while their system is live.
    for key in live:
        team_share = team.buy[key].get("rollout_project_team", 0)
        if team_share:
            support_hours += float((assets.get("project_team") or {}).get("support_hours_per_100", 0.0)) * float(team_share) / 100.0
    for key in live:
        d = team.buy[key]
        units = c["options"][key]["units"]
        pool = _pool(c, units)
        fit = sum(unit_fit(c, team, key, u) * c["units"][u]["pool"] for u in units) / pool
        fits.append(fit)
        r = c["rollout"][d["rollout"]]
        sponsor = float(d.get("rollout_sponsor", 0))
        power_users = float(d.get("rollout_power_users", 0))
        incentives = float(d.get("rollout_incentives", 0))
        redesign = float(d.get("rollout_redesign", 0))
        if key not in team.adopt:
            init_factor = (1.0 + float(effects.get("initial_sponsor", 0.0)) * sponsor / 100.0
                           + float(effects.get("initial_power_users", 0.0)) * power_users / 100.0
                           + float(effects.get("initial_incentives", 0.0)) * incentives / 100.0)
            penalty_start = float(effects.get("redesign_penalty_start", 70))
            if redesign > penalty_start:
                init_factor -= float(effects.get("redesign_penalty", 0.0)) * (redesign - penalty_start) / (100.0 - penalty_start)
            if init_factor != 1.0:
                init_factor = max(0.5, min(float(effects.get("initial_cap", 1.0)), init_factor))
            team.adopt[key] = use["initial_adoption"] * _active_training(c, team, key) * fit * init_factor
        else:
            A = team.adopt[key]
            p = r["bass_p"] + float(effects.get("bass_p_power_users", 0.0)) * power_users / 100.0 + float(effects.get("bass_p_sponsor", 0.0)) * sponsor / 100.0
            q = (r["bass_q"] + float(effects.get("bass_q_sponsor", 0.0)) * sponsor / 100.0
                 + float(effects.get("bass_q_power_users", 0.0)) * power_users / 100.0
                 + float(effects.get("bass_q_incentives", 0.0)) * incentives / 100.0)
            if p != r["bass_p"]:
                p = min(1.0, p)
            if q != r["bass_q"]:
                q = min(float(effects.get("bass_q_cap", 1.0)), q)
            team.adopt[key] = A + fit * (p + q * A) * (1 - A)
        if programs.block(c) is not None:
            adoption = programs.adoption_bonus(c, team, t, key)
            if adoption:
                team.adopt[key] = min(1.0, team.adopt[key] + adoption * (1.0 - team.adopt[key]))
        rounds_live = t - team.golive[key]
        usage = min(d["licences"], team.adopt[key]) if _licensed_training(c) else team.adopt[key]
        support_need += pool * usage * (use["support_need_new"] if rounds_live < use["settle_rounds"] else use["support_need_settled"])
    support_ratio = min(1.0, support_hours / support_need) if support_need else 1.0
    throughput = use["legacy_throughput"] if team.platform == use["legacy_platform"] else 1.0
    for key in live:
        d = team.buy[key]
        A = team.adopt[key]
        train_share = _active_training(c, team, key)
        trained = train_share + (1 - train_share) * use["on_the_job"] * c["rollout"][d["rollout"]]["promotion"]
        cap_ratio = min(1.0, d["licences"] / max(A, 1e-9), trained / max(A, 1e-9), support_ratio, throughput)
        tier_effect = _tier_row(c, d)["effect_multiplier"]
        capture = 1.0 + float(effects.get("capture_redesign", 0.0)) * float(d.get("rollout_redesign", 0)) / 100.0 + float(effects.get("capture_rights", 0.0)) * float(d.get("rollout_rights", 0)) / 100.0
        if capture != 1.0:
            capture = min(float(effects.get("capture_cap", 1.0)), capture)
        if programs.block(c) is not None:
            capture_bonus = programs.capture_bonus(c, team, t, key)
            if capture_bonus:
                capture = min(float(programs.block(c).get("capture_cap", 1.5)), capture + capture_bonus)
        align = alignment_multiplier(c, team, key, t)
        if programs.block(c) is not None:
            align_bonus = programs.alignment_bonus(c, team, t, key)
            if align_bonus:
                align = min(float(programs.block(c).get("alignment_cap", 1.35)), align + align_bonus)
        for cap, level in c["options"][key]["caps"].items():
            e = level * tier_effect * A * cap_ratio * dq_factor(c, team, cap) * capture
            if align != 1.0:
                e *= align
            E[cap] = min(1.0, max(E.get(cap, 0.0), e) if cap not in use["additive_caps"] else E.get(cap, 0.0) + e)
        bonus = _addon_cap_bonus(c, d)
        if bonus:
            for cap, value in bonus.items():
                E[cap] = min(1.0, E.get(cap, 0.0) + value * A)
    if ch9.block(c):
        bonus = ch9.capability_bonus(c, team, t)
        for cap, value in bonus.items():
            if value:
                E[cap] = min(1.0, E.get(cap, 0.0) + value)
        if "customer_analytics" in E and not ch9.analytical_ready(c, team, t, E):
            E["customer_analytics"] = 0.0
    if ch2.block(c) is not None:
        ch2.apply_derived_caps(c, team, t, E)
    fit_avg = sum(fits) / len(fits) if fits else use["fit_default"]
    return E, fit_avg


def kpis(c: dict[str, Any], team: Team, t: int, E: dict[str, float], fit_avg: float) -> dict[str, float]:
    """Step 4: each KPI closes its gap from base to best by the weighted use of its capabilities."""
    K = c["kpis"]
    k: dict[str, float] = {}
    closed: dict[str, float] = {}
    for name in K["order"]:
        rule = K["rules"][name]
        base, best = rule["base"], rule["best"]
        drift = K["drift"].get(name)
        if drift and E.get(drift["stopped_by"], 0.0) < K["drift_stop_level"]:
            base += drift["per_round"] * (t - 1)
        frac = 0.0
        for ref, wt in rule["weights"].items():
            if ref == "@fit_avg":
                frac += wt * max(0.0, (fit_avg - K["fit_link"]["floor"]) / K["fit_link"]["span"])
            elif ref.startswith("@"):
                frac += wt * closed[ref[1:]]
            else:
                frac += wt * E.get(ref, 0.0)
        frac = min(1.0, frac)
        closed[name] = frac
        k[name] = base + (best - base) * frac
    for risk in K["ai_risk"]:
        if E.get(risk["cap"], 0) > 0 and team.err[risk["entity"]] > risk["threshold"]:
            k[risk["kpi"]] -= risk["factor"] * team.err[risk["entity"]] * team.adopt.get(risk["adoption_option"], 0)
    nps = K["nps"]
    k["NPS"] = round(nps["scale"] * k[nps["from"]] + nps["offset"])
    data = c["data"]
    k["DQ_index"] = sum(max(data["dq_floor"], 1 - data["dq_slope"] * e) for e in team.err.values()) / len(team.err)
    return k


@dataclass
class Section:
    """All teams of one section, advanced together."""

    content: dict[str, Any]
    teams: list[Team]
    a0: float | None = None


def new_section(c: dict[str, Any], names: list[str]) -> Section:
    return Section(content=c, teams=[new_team(c, n) for n in names])


def run_round(section: Section, t: int, decisions: list[list[dict]], perfect_forecast: bool = False) -> list[dict]:
    """Advance every team one round. `decisions[i]` are team i's decisions for round t.
    Returns each team's KPI record for the round (also appended to team.kpi_hist)."""
    from app.transformation.why import explain_outcomes, explain_step4

    c, st = section.content, section.teams
    n = len(st)
    mk, pl = c["market"], c["plant"]
    price = mk["price0"] * (1 - mk["price_decline"]) ** (t - 1)
    mat_cost = pl["material_cost0"] * (1 - pl["material_decline"]) ** (t - 1)
    season = mk["season"][(t - 1) % len(mk["season"])]
    market = n * mk["team_base_mwh"] * (1 + mk["incumbent_slots"]) * (1 + mk["volume_growth"]) ** (t - 1) * season
    ks = []
    Es: list[dict[str, float]] = []
    for s, dec in zip(st, decisions):
        apply_decisions(c, s, t, dec)
        update_data_quality(c, s, t)
        audit_report = None
        if governance_block(c) is not None:
            audit_report = run_governance_audit(c, s, t)
            if audit_report is not None:
                s.audit_history.append(audit_report)
        E, fit_avg = effective_use(c, s, t)
        s.E = E
        Es.append(E)
        record = kpis(c, s, t, E, fit_avg)
        if governance_block(c) is not None:
            record["governance_policy"] = governance_policy_for_team(c, s) or {}
        if audit_report is not None:
            record["audit_report"] = audit_report
        record["why"] = explain_step4(c, s, t, E, fit_avg)
        if inbox.block(c) is not None:
            response_kpis = inbox.apply_kpi_effects(c, s, record, record["why"])
            response_rows = inbox.responses_for_round(c, s, t)
            record["request_responses"] = response_rows
            if response_rows or response_kpis:
                record["why"]["request_responses"] = {
                    "value": len(response_rows),
                    "inputs": [{"name": kpi, "level": delta} for kpi, delta in sorted(response_kpis.items())],
                }
        if programs.block(c) is not None:
            program_kpis = programs.apply_record_effects(c, s, t, record, record["why"])
            program_rows = programs.rows_for_round(c, s, t)
            if program_rows or program_kpis:
                record["programs"] = program_rows
                record["why"]["programs"] = {
                    "value": sum(1 for row in program_rows if row["status"] == "active" and row["applied"]),
                    "inputs": [
                        {"name": row["code"], "level": 1.0 if row["applied"] else 0.0,
                         "status": row["status"], "note": row["effect_note"]}
                        for row in program_rows
                    ],
                }
        if lab.block(c) is not None:
            lab_kpis, lab_rows = lab.apply_record_effects(c, s, t, record, record["why"])
            if lab_rows:
                record["lab"] = lab_rows
                record["why"]["lab"] = {
                    "value": sum(1 for row in lab_rows if row["applied"]),
                    "inputs": [
                        {"name": row["code"], "level": 1.0 if row["applied"] else 0.0,
                         "status": row["status"], "note": row["effect_note"]}
                        for row in lab_rows
                    ],
                }
        if challenges.block(c) is not None:
            challenge_kpis = challenges.apply_kpi_effects(c, s, record, record["why"], t)
            challenge_rows = challenges.rows_for_round(c, s, t)
            if challenge_rows:
                record["challenges"] = challenge_rows
                record["why"]["challenges"] = {
                    "value": len(challenge_rows),
                    "inputs": [
                        {"name": row["id"], "level": 1.0, "status": row["response_label"],
                         "note": row["effect_text"], "dimension": row["moral_dimension"],
                         "chapter": row["chapter"]}
                        for row in challenge_rows
                    ],
                }
                if challenge_kpis:
                    record["why"]["challenges"]["kpis"] = challenge_kpis
        ks.append(record)
    effect_states: list[dict[str, Any]] = []
    for s, m in zip(st, ks):
        state = ch9.effect_state(c, s) if ch9.block(c) else {}
        effect_states.append(state)
        if state.get("forecast_penalty", 0.0) > 0:
            m["forecast_q"] = max(0.0, m["forecast_q"] - state["forecast_penalty"])
            m["why"]["forecast_q"]["value"] = m["forecast_q"]
            m["why"]["forecast_q"]["bullwhip_penalty"] = {
                "prior": state["prior"], "threshold": state["threshold"],
                "penalty": state["forecast_penalty"], "policy": state["policy"],
            }
    at = mk["attractiveness"]
    A = []
    for s, m in zip(st, ks):
        quality = (m[at["quality_kpi"]] - at["quality_floor"]) / at["quality_span"]
        place = m[at["place_kpi"]] * s.fill
        A.append(at["quality"] * quality + at["place"] * place + at["order_ease"] * m["order_ease"] + at["service"] * m["service"])
    if section.a0 is None:
        section.a0 = A[0]
    a_inc = section.a0 * (1 + mk["incumbent_gain"]) ** (t - 1)
    denom = sum(a ** mk["share_k"] for a in A) + mk["incumbent_slots"] * n * a_inc ** mk["share_k"]
    shares = [a ** mk["share_k"] / denom for a in A]  # K5, before the churn adjustment
    demand = [market * share * (1 + mk["churn_base"] - s.churn_prev) for share, s in zip(shares, st)]
    forecast = [d if perfect_forecast else m["forecast_q"] * d + (1 - m["forecast_q"]) * s.last_demand
                for s, m, d in zip(st, ks, demand)]
    plan = []
    buffer_amounts = []
    for f, s, state in zip(forecast, st, effect_states):
        share = state.get("buffer_share", 0.0) if state else 0.0
        if share > 0:
            buffer_amount = f * share
            plan.append(max(0.0, f + buffer_amount - s.inv))
            buffer_amounts.append(buffer_amount)
        else:
            plan.append(max(0.0, f - s.inv))
            buffer_amounts.append(0.0)
    order = [p / m["K11_yield"] for p, m in zip(plan, ks)]
    sup = c["suppliers"]
    pay = sup["payment"]
    got = [0.0] * n
    for supplier in sup["list"]:
        cap_share, w = supplier["share"], supplier["weights"]
        base_cap = n * sup["base_per_team"] * (1 + sup["growth"]) ** (t - 1) * cap_share
        B = []
        for m, state in zip(ks, effect_states):
            value = (w["visibility"] * m["visibility"]
                     + w["payment"] * (m[pay["kpi"]] - pay["floor"]) / pay["span"]
                     + w["stability"] * m["forecast_q"])
            penalty = state.get("supplier_stability_penalty", 0.0) if state else 0.0
            if penalty > 0:
                floor = float((ch9.block(c) or {}).get("effects", {}).get("supplier_floor", 0.02))
                value = max(floor, value - penalty)
            B.append(value)
        bsum = sum(b ** sup["k"] for b in B)
        want = [o * cap_share for o in order]
        dedicated = [sup["commit"] * m["visibility"] * s.last_order * cap_share for s, m in zip(st, ks)]
        alloc = [base_cap * b ** sup["k"] / bsum + dd for b, dd in zip(B, dedicated)]
        g = [min(w_, a) for w_, a in zip(want, alloc)]
        spare = base_cap + sum(dedicated) - sum(g)
        short = [w_ - x for w_, x in zip(want, g)]
        if spare > 0 and sum(short) > 0:
            tot = sum(short)
            g = [x + min(sh, spare * sh / tot) for x, sh in zip(g, short)]
        got = [a + b for a, b in zip(got, g)]
    uc = c["unit_costs"]
    for i, s in enumerate(st):
        m = ks[i]
        cap = pl["capacity0"] * (1 + mk["volume_growth"]) ** (t - 1) * m["K18_uptime"]
        made = min(got[i] * m["K11_yield"], cap)
        avail = made + s.inv
        sold = min(demand[i], avail)
        s.inv = avail - sold
        fill = sold / demand[i] if demand[i] else 1.0
        rev = sold * price
        materials = sold * mat_cost / m["K11_yield"]
        conversion = pl["conversion_fixed"] + pl["downtime_cost"] * (1 - m["K18_uptime"])
        unit_costs = uc["base"]
        for term in uc["savings"]:
            unit_costs -= term["coefficient"] * (m[term["kpi"]] - term["reference"])
        carry = s.inv * mat_cost * pl["carry_rate"]
        gm = rev - materials - conversion
        op = gm - unit_costs - carry
        m["K17_fc_acc"] = 1 - abs(forecast[i] - demand[i]) / demand[i]
        m["K3_cost_kwh"] = (materials + conversion) / sold * 1000 if sold else 0.0
        m["K9_fill"] = fill
        m["K14_supply_fill"] = got[i] / order[i] if order[i] else 1.0
        m["op_margin"] = op / rev if rev else 0.0
        m["revenue"], m["gross_margin"], m["operating_profit"] = rev, gm, op
        m["demand"], m["forecast"], m["ordered"], m["received"], m["sold"] = demand[i], forecast[i], order[i], got[i], sold
        s.rev += rev; s.gm += gm; s.op += op
        s.fill = fill
        s.churn_prev = m["K6_churn"]
        s.last_demand = demand[i]
        s.last_order = order[i]
        team_E = Es[i]
        if ch9.block(c):
            s.demand_history.append(demand[i])
            s.order_history.append(order[i])
            policy_key = ch9.policy_for_team(c, s)
            state = effect_states[i] or {}
            bullwhip = ch9.compute_current(c, s, t, m, team_E, {
                **state,
                "threshold": state.get("threshold", 1.05),
            } if state else None, policy_key)
            m["K23_bullwhip"] = bullwhip["value"]
            m["bullwhip"] = bullwhip
            m["why"]["K23_bullwhip"] = {
                "value": bullwhip["value"],
                "inputs": [
                    {"name": "raw", "level": bullwhip["raw"]},
                    {"name": "damp", "level": bullwhip["damp"]},
                    {"name": "prior", "level": (state or {}).get("prior", bullwhip["value"])},
                ],
            }
            s.bullwhip_prev = bullwhip["value"]
            crm = ch9.crm_state(c, s, t, team_E)
            if crm is not None:
                m["crm"] = crm
                m["why"]["crm"] = {"value": 1.0 if crm["analytical"]["enabled"] else 0.0,
                                   "inputs": crm["analytical"]["prerequisites"]}
        if ch2.block(c) is not None:
            system_state = ch2.role_state(c, s, t, team_E)
            if system_state is not None:
                m["system_types"] = system_state
                m["why"]["system_types"] = {
                    "value": 1.0 if system_state["dss_enabled"] else 0.0,
                    "inputs": [
                        {"name": "dss_enabled", "level": 1.0 if system_state["dss_enabled"] else 0.0},
                        {"name": "ess_enabled", "level": 1.0 if system_state["ess_enabled"] else 0.0},
                    ],
                }
        m["why"].update(explain_outcomes(
            revenue=rev, sold=sold, price=price, operating_profit=op,
            materials=materials, conversion=conversion, demand=demand[i], forecast=forecast[i],
            ordered=order[i], received=got[i], op_margin=m["op_margin"], k3=m["K3_cost_kwh"],
            k9=m["K9_fill"], k14=m["K14_supply_fill"], k17=m["K17_fc_acc"],
        ))
        if lab.block(c) is not None:
            lab.apply_late_effects(c, s, t, m, m["why"])
        history = [row["operating_profit"] for row in s.kpi_hist] + [op]
        opening = history[0]
        m["K4_value"] = sum(value - opening for value in history) - s.spend
        m["K5_share"] = shares[i]
        best_train: dict[str, float] = {}
        for key, decision in s.buy.items():
            share = float(decision["train"])
            for unit in c["options"][key]["units"]:
                best_train[unit] = max(best_train.get(unit, 0.0), share)
        for target, decision in s.existing_training.items():
            share = _effective_train(c, decision)
            for unit in _existing_units(c, target):
                best_train[unit] = max(best_train.get(unit, 0.0), share)
        users = sum(unit["pool"] for unit in c["units"].values())
        trained = sum(c["units"][unit]["pool"] * share for unit, share in best_train.items())
        m["K19_trained"] = trained / users
        covered = set()
        for key, promised in s.promised.items():
            if s.golive.get(key, 99) <= t and s.golive[key] == promised:
                covered.add(c["options"][key]["need"])
        m["K22_on_time"] = len(covered) / c["scoring"]["needs"]
        m["why"]["K4_value"] = {"value": m["K4_value"], "inputs": [
            {"name": "spend", "level": s.spend},
            {"name": "operating_profit_r1", "level": opening},
        ]}
        m["why"]["K5_share"] = {"value": m["K5_share"], "inputs": [
            {"name": "attractiveness", "level": A[i]},
            {"name": "share_k", "level": mk["share_k"]},
        ]}
        m["why"]["K19_trained"] = {"value": m["K19_trained"], "inputs": [
            {"name": unit, "level": share, "pool": c["units"][unit]["pool"]} for unit, share in sorted(best_train.items())
        ] or [{"name": "users", "level": users}]}
        m["why"]["K22_on_time"] = {"value": m["K22_on_time"], "inputs": [
            {"name": "needs", "level": c["scoring"]["needs"]},
            {"name": "on_time", "level": len(covered)},
        ]}
        from app.transformation.score import score_record
        scored = score_record(c, m)
        m["perspectives"] = scored["perspectives"]
        m["firm_score"] = scored["firm"]
        s.kpi_hist.append(m)
        s.rows.append((t, round(demand[i], 1), round(forecast[i], 1), round(order[i], 1),
                       round(got[i], 1), round(sold, 1), round(s.inv, 1), round(rev, 2),
                       round(m["K11_yield"], 3), round(m["K8_on_time"], 3),
                       round(m["forecast_q"], 2), round(m["K15_ap_match"], 3),
                       round(m["K17_fc_acc"], 3), round(s.budget_left, 2)))
    if c.get("objectives"):
        derived = assign_competitive_advantage(c, ks)
        for index, (team_state, record) in enumerate(zip(st, ks)):
            record["objectives_selected"] = list(getattr(team_state, "objectives", []) or [])
            if derived[index] is not None:
                record["competitive_advantage"] = derived[index]
    return ks


def script_decisions(c: dict[str, Any], script: str, t: int) -> list[dict]:
    """A pack archetype script's decisions for round t (decision dicts without 'round')."""
    return [{k: v for k, v in row.items() if k != "round"} for row in c["scripts"][script] if row["round"] == t]


def run_scripts(c: dict[str, Any], scripts: list[str], perfect_forecast: bool = False) -> Section:
    """Play whole games from the pack's archetype scripts (golden runs and rehearsals)."""
    section = new_section(c, scripts)
    for t in range(1, c["rounds"] + 1):
        run_round(section, t, [script_decisions(c, name, t) for name in scripts], perfect_forecast)
    return section


def fresh(c: dict[str, Any]) -> dict[str, Any]:
    """A deep copy, so a caller's experiments cannot change loaded content."""
    return copy.deepcopy(c)
