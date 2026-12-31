"""Runtime bridge for 0.9.0 packs carrying a `competition:` block.

The pure engine lives in `competition.py`. This module connects it to the existing
transformation runtime: legacy Team projections for shared presenters, persistence of
compact section state, sheet validation, and external-effect hooks for the existing
0.8 governance / Inbox / challenges / IT Lab / supply-chain modules.
"""
from __future__ import annotations

import copy
from dataclasses import asdict
from typing import Any

from app.transformation import challenges, ch2, ch9, governance, inbox, lab
from app.transformation.competition import (
    DecisionError,
    new_section,
    run_round,
    section_from_state,
    section_to_state,
    validate_team_round,
)
from app.transformation.model import (
    DecisionError as LegacyDecisionError,
    Team,
    apply_decisions,
    effective_use,
    new_team,
)

EXTERNAL_DECISION_KEYS = {"governance", "supply_chain", "request_response", "challenge_response", "lab"}

# Legacy 0.8 KPI keys used by inbox/challenge/lab effect payloads -> 0.9 KPI keys.
LEGACY_KPI_MAP = {
    "K3_cost_kwh": "cost_kwh",
    "K5_share": "share",
    "K6_churn": "churn",
    "NPS": "nps",
    "K8_on_time": "on_time",
    "K9_fill": "fill",
    "K11_yield": "yield",
    "K12_inv_acc": "inventory_accuracy",
    "K14_supply_fill": "supplier_fill",
    "K15_ap_match": "ap_match",
    "K16_close_days": "close_days",
    "K17_fc_acc": "forecast_accuracy",
    "forecast_q": "forecast_accuracy",
    "K18_uptime": "uptime",
    "K19_trained": "trained",
    "K20_turnover": "turnover",
    "DQ_index": "dq_index",
}


def is_competition(content: dict[str, Any] | None) -> bool:
    return isinstance(content, dict) and isinstance(content.get("competition"), dict)


def block(content: dict[str, Any]) -> dict[str, Any]:
    return content["competition"]


def _team_to_json(team: Team) -> dict[str, Any]:
    data = asdict(team)
    for name in ("governed", "cleansing", "audited"):
        data[name] = sorted(data[name])
    data["platform_pending"] = list(team.platform_pending) if team.platform_pending else None
    data["rows"] = [list(row) for row in team.rows]
    return data


def initial_team_projection(content: dict[str, Any], key: str) -> Team:
    team = new_team(content, str(key))
    team.err = {entity: float(value) for entity, value in block(content)["data"]["entities"].items()}
    team.objectives = []
    return team


def initial_section_state(content: dict[str, Any], team_specs: list[dict[str, Any]]) -> dict[str, Any]:
    if "_opening_state" in content:
        return content["_opening_state"]
    return section_to_state(new_section(block(content), copy.deepcopy(team_specs)))


def find_firm(content: dict[str, Any], competition_state: dict[str, Any] | None,
              team_key: str, strategy: str = "cost_leadership",
              objectives: list[str] | None = None):
    competition_state = competition_state or content.get("_opening_state")
    if competition_state:
        section = section_from_state(block(content), competition_state)
        for team in section.teams:
            if team.key == str(team_key):
                return team
        raise DecisionError("No operating records for this team")
    section = new_section(block(content), [{
        "key": str(team_key), "name": str(team_key), "strategy": strategy,
        "objectives": list(objectives or []),
    }])
    return section.teams[0]


def _split_decisions(decisions: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], bool]:
    engine: list[dict[str, Any]] = []
    has_external = False
    for decision in decisions:
        if isinstance(decision, dict) and any(key in decision for key in EXTERNAL_DECISION_KEYS):
            has_external = True
            continue
        engine.append(decision)
    return engine, has_external


def _legacy_preview(content: dict[str, Any], base_team: Team, round_number: int,
                    decisions: list[dict[str, Any]]) -> tuple[Team, dict[str, float]]:
    if content["competition"].get("operations_profile"):
        from app.transformation.operations import check_purchase
        for d in decisions:
            if "buy" in d:
                check_purchase(content["competition"], d["buy"], d.get("addons", {}))
    preview = copy.deepcopy(base_team)
    preview.budget_left = 1000.0  # legacy economics are not authoritative for 0.9
    before = dict(preview.spend_lines)
    try:
        apply_decisions(content, preview, round_number, [d for d in decisions if not {"ap_policy", "ap_transfer", "ap_route", "ap_staff", "stock_count", "collections", "guide_access", "ap_parallel", "ap_lifecycle", "implementation", "bsc"}.intersection(d)])
    except LegacyDecisionError as exc:
        raise DecisionError(str(exc)) from exc
    return preview, before


def _map_legacy_kpi_effects(raw: dict[str, Any]) -> tuple[dict[str, float], dict[str, float], dict[str, float]]:
    kpi_deltas: dict[str, float] = {}
    attr_deltas: dict[str, float] = {}
    supplier_deltas: dict[str, float] = {}
    for key, raw_delta in raw.items():
        delta = float(raw_delta)
        if not delta:
            continue
        if key in LEGACY_KPI_MAP:
            kpi_deltas[LEGACY_KPI_MAP[key]] = kpi_deltas.get(LEGACY_KPI_MAP[key], 0.0) + delta
        elif key == "service":
            attr_deltas["service"] = attr_deltas.get("service", 0.0) + delta
        elif key == "visibility":
            supplier_deltas["visibility"] = supplier_deltas.get("visibility", 0.0) + delta
        elif key == "K10_warranty":
            # Lower warranty days is better; translate into customer advocacy points.
            kpi_deltas["nps"] = kpi_deltas.get("nps", 0.0) - delta * 0.5
        elif key == "K13_recv_err":
            kpi_deltas["inventory_accuracy"] = kpi_deltas.get("inventory_accuracy", 0.0) - delta * 0.5
        elif key == "K21_hire_days":
            kpi_deltas["trust"] = kpi_deltas.get("trust", 0.0) - delta * 0.002
        elif key == "K4_value":
            kpi_deltas["op_margin"] = kpi_deltas.get("op_margin", 0.0) + delta * 0.01
    return kpi_deltas, attr_deltas, supplier_deltas


def build_external_effects(content: dict[str, Any], preview: Team, round_number: int,
                           decisions: list[dict[str, Any]],
                           before_spend: dict[str, float]) -> dict[str, Any]:
    """Translate existing-0.8 module outcomes into engine external-effect hooks."""
    effects: dict[str, Any] = {}
    ext_prefixes = ("governance", "supply-chain signals", "inbox ", "challenge ", "lab ")
    budget_debit = 0.0
    for line, value in preview.spend_lines.items():
        delta = float(value) - float(before_spend.get(line, 0.0))
        if delta and line.startswith(ext_prefixes):
            budget_debit += delta
    if abs(budget_debit) > 1e-12:
        effects["budget_debit"] = round(budget_debit, 12)

    error_deltas: dict[str, float] = {}
    raw_kpi_effects: dict[str, float] = {}
    attr_deltas: dict[str, float] = {}
    supplier_deltas: dict[str, float] = {}
    notes: list[str] = []

    response_effects = getattr(preview, "response_effects", {}) or {}
    for entity, delta in (response_effects.get("error_adjust") or {}).items():
        error_deltas[entity] = error_deltas.get(entity, 0.0) + float(delta)
    for kpi, delta in (response_effects.get("kpi_effects") or {}).items():
        raw_kpi_effects[kpi] = raw_kpi_effects.get(kpi, 0.0) + float(delta)

    challenge_effects = getattr(preview, "challenge_effects", {}) or {}
    for entity, delta in (challenge_effects.get("error_adjust") or {}).items():
        error_deltas[entity] = error_deltas.get(entity, 0.0) + float(delta)
    for kpi, delta in (challenge_effects.get("kpi_effects") or {}).items():
        raw_kpi_effects[kpi] = raw_kpi_effects.get(kpi, 0.0) + float(delta)
    nps_delta = float(challenge_effects.get("nps_delta") or 0.0)
    if nps_delta:
        raw_kpi_effects["NPS"] = raw_kpi_effects.get("NPS", 0.0) + nps_delta

    adoption_delta = 0.0
    delay_rounds = 0
    for response in (getattr(preview, "challenge_responses", {}) or {}).values():
        if not isinstance(response, dict) or int(response.get("round", -1)) != round_number:
            continue
        applied = response.get("applied") or {}
        adoption_delta += float(applied.get("adoption_delta") or 0.0)
        delay_rounds = max(delay_rounds, int(applied.get("delay_rounds") or 0))
    if adoption_delta:
        effects["unit_adoption_delta"] = adoption_delta
    if delay_rounds:
        lead_slip = {key: delay_rounds for key, go_live in (getattr(preview, "golive", {}) or {}).items()
                     if int(go_live) > round_number}
        if lead_slip:
            effects["lead_slip"] = lead_slip

    # IT Lab: active deployed module effects for this round. A lab failure must be
    # recorded (never silently treated as "no lab this round").
    if lab.block(content) is not None:
        lab_error = None
        try:
            lab_rows = lab.rows_for_round(content, preview, round_number)
        except Exception as exc:  # pragma: no cover - exercised with a patched failure
            lab_rows = []
            lab_error = f"{type(exc).__name__}: {exc}"
            notes.append(f"IT Lab effects could not be applied: {lab_error}")
        if lab_error:
            effects["lab_error"] = lab_error
        for row in lab_rows:
            if not row.get("applied"):
                continue
            for kpi, delta in (row.get("kpi_effects") or {}).items():
                raw_kpi_effects[kpi] = raw_kpi_effects.get(kpi, 0.0) + float(delta)

    # Derived DSS/ESS capabilities from the 0.8 chapter-2 role model. The 0.9 engine
    # computes capabilities from options/offers; this hook carries the same derived
    # levels that the 0.8 effective-use path grants when the prerequisites are live.
    if ch2.block(content) is not None:
        try:
            preview_E, _fit = effective_use(content, preview, round_number)
            role_state = ch2.role_state(content, preview, round_number, preview_E)
            derived = (role_state or {}).get("derived_caps") or {}
            derived_positive = {str(key): float(value) for key, value in derived.items()
                                if float(value or 0.0) > 0.0}
            if derived_positive:
                effects["derived_caps"] = derived_positive
                notes.append("Derived capability active: " + ", ".join(
                    f"{key} {value:.2f}" for key, value in derived_positive.items()))
        except Exception as exc:  # pragma: no cover - defensive; surfaced in notes
            notes.append(f"Derived capability check failed: {type(exc).__name__}: {exc}")

    # Governance policy: drift/cleanse multipliers and recurring audit cadence.
    if governance.block(content) is not None:
        policy = governance.policy_for_team(content, preview)
        drift = governance.drift_multiplier(content, policy)
        if abs(drift - 1.0) > 1e-12:
            effects["data_drift_multiplier"] = drift
        base_cleanse = float(block(content)["constants"]["data"]["cleanse_factor"])
        cleanse = governance.cleanse_factor(content, policy, base_cleanse)
        if abs(cleanse - base_cleanse) > 1e-12:
            effects["data_cleanse_factor"] = cleanse
        audit_key = (policy or {}).get("audit_cadence")
        if audit_key in ("sample", "full"):
            option = ((governance.fields(content).get("audit_cadence") or {}).get("options") or {}).get(audit_key) or {}
            entities = option.get("sample_entities") if audit_key == "sample" else list(content["data"]["entities"])
            step = 0.004 if audit_key == "sample" else 0.008
            for entity in entities or []:
                if entity in block(content)["data"]["entities"]:
                    error_deltas[entity] = error_deltas.get(entity, 0.0) - step

    # Supply-chain signal sharing: capability/visibility bonus and policies already charged.
    if ch9.block(content) is not None:
        bonuses = ch9.capability_bonus(content, preview, round_number)
        for key, value in bonuses.items():
            if key == "visibility":
                supplier_deltas["visibility"] = supplier_deltas.get("visibility", 0.0) + float(value)
            else:
                bonus_map = effects.setdefault("capability_offer_bonus", {})
                bonus_map[key] = bonus_map.get(key, 0.0) + float(value)

    handled_external_kpis = set(LEGACY_KPI_MAP) | {
        "service", "visibility", "K10_warranty", "K13_recv_err", "K21_hire_days", "K4_value",
    }
    unmapped = sorted(str(key) for key, value in raw_kpi_effects.items()
                      if abs(float(value or 0.0)) > 1e-12 and str(key) not in handled_external_kpis)
    if unmapped:
        notes.append("Unmapped external KPI effects ignored: " + ", ".join(unmapped))
    kpi_deltas, attr_deltas, mapped_supplier = _map_legacy_kpi_effects(raw_kpi_effects)
    for key, value in mapped_supplier.items():
        supplier_deltas[key] = supplier_deltas.get(key, 0.0) + value

    if error_deltas:
        effects["error_deltas"] = error_deltas
    if kpi_deltas:
        effects["kpi_deltas"] = kpi_deltas
    if attr_deltas:
        effects["customer_attr_deltas"] = attr_deltas
    if supplier_deltas:
        effects["supplier_evidence_deltas"] = supplier_deltas
    if notes:
        effects["notes"] = notes
    return effects


def preview_budget(content: dict[str, Any], competition_state: dict[str, Any] | None,
                   round_number: int, legacy_team: Team, decisions: list[dict[str, Any]],
                   initial_strategy: str = "cost_leadership") -> float:
    """Validate a sheet's 0.9 decisions and return the projected transformation budget."""
    if competition_state:
        firm = find_firm(content, competition_state, legacy_team.name)
    else:
        firm = find_firm(content, None, legacy_team.name, strategy=initial_strategy,
                         objectives=list(legacy_team.objectives))
    preview, before = _legacy_preview(content, legacy_team, round_number, decisions)
    effects = build_external_effects(content, preview, round_number, decisions, before)
    engine_decisions, _has_external = _split_decisions(decisions)
    trace = validate_team_round(block(content), firm, round_number, engine_decisions, effects)
    return float(trace["budget_left"])


def validate_competition_sheet(content: dict[str, Any], competition_state: dict[str, Any] | None,
                               round_number: int, legacy_base: Team,
                               decisions: list[dict[str, Any]], initial_strategy: str = "cost_leadership") -> None:
    if competition_state:
        firm = find_firm(content, competition_state, legacy_base.name)
    else:
        firm = find_firm(content, None, legacy_base.name, strategy=initial_strategy,
                         objectives=list(legacy_base.objectives))
    preview, before = _legacy_preview(content, legacy_base, round_number, decisions)
    effects = build_external_effects(content, preview, round_number, decisions, before)
    engine_decisions, _has_external = _split_decisions(decisions)
    validate_team_round(block(content), firm, round_number, engine_decisions, effects)


def _platform_from_firm(firm, base_platform: str) -> str:
    for key, platform in (("cloud", "cloud"), ("onprem", "onprem"), ("hybrid_plat", "hybrid")):
        option = firm.options.get(key)
        if option is not None and option.go_live is not None:
            return platform
    return base_platform or "legacy"


def project_team(content: dict[str, Any], base: Team, firm, record: dict[str, Any], round_no: int) -> Team:
    """Project competitive firm state onto the shared legacy Team shape for presenters."""
    team = copy.deepcopy(base)
    team.err = {entity: float(value) for entity, value in firm.err.items()}
    team.governed = set(firm.governed)
    team.cleansing = set(firm.cleansing)
    team.audited = set(firm.audited)
    team.hires = dict(firm.hires)
    team.objectives = list(firm.objectives)
    team.objective_changes = max(int(base.objective_changes), 1 if firm.objective_changed_after else 0)
    team.objective_disruption_until = int(firm.objective_disruption_until)
    team.budget_left = float(firm.budget_left)
    team.golive = {key: int(opt.go_live) for key, opt in firm.options.items()}
    team.buy = {key: copy.deepcopy(opt.decision) for key, opt in firm.options.items()}
    adopt: dict[str, float] = {}
    for key, opt in firm.options.items():
        total_weight = sum(float(opt.unit_scope.get(u, 0.0)) for u in opt.unit_scope)
        if total_weight <= 0:
            adopt[key] = 0.0
            continue
        adopt[key] = sum(float(opt.unit_scope.get(u, 0.0)) * float(firm.unit_state.get(u, {}).get("adoption", 0.0))
                         for u in opt.unit_scope) / total_weight
    team.adopt = adopt
    team.existing_training = {
        target: {"existing_training": target, "train": float(share)}
        for target, share in firm.train_existing_targets.items()
    }
    team.platform = _platform_from_firm(firm, base.platform)
    team.inv = float(firm.inventory_units)
    team.last_demand = float(firm.last_demand)
    team.fill = float(record["kpis"]["fill"])
    team.rev = float(record.get("revenue", record["ops"]["revenue"]))
    team.gm = float(record.get("gross_margin", 0.0))
    team.op = float(record.get("operating_profit", record["income_statement"]["operating_profit"]))
    team.churn_prev = float(record["kpis"]["churn"])
    team.last_order = float(record["ops"]["p0_limited"])
    team.E = dict(record["capabilities"])
    team.rows = [list(row) for row in base.rows]
    # Preserve module state updated on the legacy preview (programmes, lab, inbox, challenges,
    # governance, supply-chain policy, audit history); only competition-owned fields above
    # are authoritative for the new engine.
    team.spend = float(base.spend)
    team.spend_lines = dict(base.spend_lines)
    return team


def initial_strategy_from_session(session: Any, instance_id: int, team_id: int) -> str:
    """Initial declared strategy for a team from the simulation checkpoint (if any)."""
    try:
        from app.simulation.models import SimulationCheckpointV1
        checkpoint = session.get(SimulationCheckpointV1, (instance_id, team_id, 0))
        state = checkpoint.state if checkpoint is not None and isinstance(checkpoint.state, dict) else {}
        strategy = str(state.get("strategy") or "cost_leadership")
        return strategy if strategy in {"cost_leadership", "differentiation", "customer_supplier_integrity",
                                        "customer_supplier_intimacy", "focus_strategy"} else "cost_leadership"
    except Exception:
        return "cost_leadership"


def run_section_competition(content: dict[str, Any], team_ids: list[int],
                            decisions_by_team: dict[int, list[dict[str, Any]]],
                            initial_strategies: dict[int, str],
                            prior: Any, prior_rows: list[Any], round_number: int,
                            team_names: dict[int, str] | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """Advance one section round on the competitive engine; return (state, results)."""
    pack = block(content)
    if prior is not None and isinstance(prior.state, dict) and prior.state.get("competition"):
        history_by_team: dict[str, list[dict[str, Any]]] = {}
        ordered = sorted(prior_rows, key=lambda row: row.round)
        for team_id in team_ids:
            key = str(team_id)
            history_by_team[key] = content.get("_legacy_records", {}).get(key, []) + [
                row.results[key]["record"]
                for row in ordered
                if key in (row.results or {}) and isinstance(row.results[key], dict) and "record" in row.results[key]
            ]
        section = section_from_state(pack, prior.state["competition"], records_by_team=history_by_team)
    elif "_opening_state" in content:
        section = section_from_state(pack, content["_opening_state"], content["_legacy_records"])
    else:
        names = team_names or {}
        specs = [{"key": str(team_id), "name": names.get(team_id, str(team_id)),
                  "strategy": initial_strategies.get(team_id, "cost_leadership"), "objectives": []}
                 for team_id in team_ids]
        section = new_section(pack, specs)

    from app.transformation.runtime import team_from_json  # lazy to avoid import cycle
    previews: dict[str, Team] = {}
    engine_decisions: dict[str, list[dict[str, Any]]] = {}
    effects: dict[str, dict[str, Any]] = {}
    for team_id in team_ids:
        key = str(team_id)
        prior_team_json = (prior.state.get("teams") or {}).get(key) if prior is not None and isinstance(prior.state, dict) else None
        legacy_base = team_from_json(prior_team_json) if prior_team_json else initial_team_projection(content, key)
        decisions = decisions_by_team.get(team_id, [])
        preview, before = _legacy_preview(content, legacy_base, round_number, decisions)
        previews[key] = preview
        engine_decisions[key] = _split_decisions(decisions)[0]
        effects[key] = build_external_effects(content, preview, round_number, decisions, before)

    records = run_round(section, engine_decisions, external_effects=effects)
    teams_json: dict[str, Any] = {}
    results: dict[str, Any] = {}
    for team_id in team_ids:
        key = str(team_id)
        firm = next(team for team in section.teams if team.key == key)
        record = records[key]
        updated = project_team(content, previews[key], firm, record, round_number)
        teams_json[key] = _team_to_json(updated)
        results[key] = {"decisions": decisions_by_team.get(team_id, []), "record": record}
    state = {"a0": None, "teams": teams_json, "competition": section_to_state(section)}
    return state, results
