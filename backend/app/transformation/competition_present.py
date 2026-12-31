"""Student-facing competitive payload (baseline, industry board, stakeholder strip, bridges)."""
from __future__ import annotations

from app import scorecard_weights
import copy
from typing import Any

from app.transformation import competition_explain as explain, invoice_register, competition_scoring
from app.transformation import score_evidence, operations, workspace, portfolio, implementation, process_rules
from app.transformation.competition import DecisionError, COMPANY_OPENING_PROFILES, new_section, section_from_state

ATTR_LABELS = {
    "price_value": "Price value", "quality": "Quality", "availability": "Availability",
    "ease": "Ease of doing business", "service": "Service", "innovation": "Innovation",
}


def _weighted_share(shares: dict[str, float], block: dict[str, Any], index: int | None = None) -> float:
    total = sum(float(seg["base_units"]) for seg in block["segments"])
    out = 0.0
    for seg in block["segments"]:
        history = shares.get(seg["key"]) or [0.0]
        value = history[index] if index is not None and len(history) > index else history[-1]
        out += float(seg["base_units"]) * float(value)
    return out / total if total else 0.0


def _config_section(content: dict[str, Any], teams: list[Any], strategies_by_id: dict[int, str],
                    round_number: int, prior: Any) -> tuple[dict[str, Any], Any]:
    block = content["competition"]
    comp_state = None
    if prior is not None and isinstance(prior.state, dict):
        comp_state = prior.state.get("competition")
    comp_state = comp_state or content.get("_opening_state")
    if comp_state:
        return comp_state, section_from_state(block, comp_state)
    specs = [{"key": str(row.id), "name": row.name,
              "strategy": strategies_by_id.get(row.id, "cost_leadership"), "objectives": []}
             for row in teams]
    section = new_section(block, specs)
    from app.transformation.competition import section_to_state
    return section_to_state(section), section


def _start_shares(block: dict[str, Any], firm: Any) -> dict[str, float]:
    stored = getattr(firm, "start_shares", None) or {}
    if stored:
        return {str(key): float(value) for key, value in stored.items()}
    out: dict[str, float] = {}
    history = getattr(firm, "share_history", None) or {}
    for seg in block["segments"]:
        series = history.get(seg["key"]) or []
        out[seg["key"]] = float(series[0]) if series else float(firm.start_share)
    return out


def _start_demand_by_segment(block: dict[str, Any], firm: Any) -> dict[str, float]:
    stored = getattr(firm, "start_demand_by_segment", None) or {}
    if stored:
        return {str(key): float(value) for key, value in stored.items()}
    shares = _start_shares(block, firm)
    from app.transformation.competition import segment_potential
    return {seg["key"]: float(segment_potential(block, seg, 1) * shares.get(seg["key"], 0.0))
            for seg in block["segments"]}


def _baseline_view(block: dict[str, Any], firm: Any) -> dict[str, Any]:
    score = firm.baseline_score
    snapshot = firm.baseline_snapshot or {}
    opening = snapshot if block.get("legacy_year") else {}
    return {
        "opening_index": score["firm_score"],
        # Compatibility alias for older clients/tests that still read common_index.
        "common_index": score["firm_score"],
        "firm_score": score["firm_score"],
        "perspectives": score["perspectives"],
        "kpi_indices": score["kpi_indices"],
        "kpis": firm.baseline_kpis,
        "start_share": firm.start_share,
        "start_shares": _start_shares(block, firm),
        "start_demand_by_segment": opening.get("demand_by_segment") or _start_demand_by_segment(block, firm),
        "start_revenue": firm.start_revenue,
        "rank": snapshot.get("rank"),
        "shares": copy.deepcopy(snapshot.get("shares") or _start_shares(block, firm)),
        "demand_by_segment": copy.deepcopy(snapshot.get("demand_by_segment") or _start_demand_by_segment(block, firm)),
        "revenue": snapshot.get("revenue", firm.start_revenue),
        "operating_profit": snapshot.get("operating_profit"),
        "income_statement": copy.deepcopy(snapshot.get("income_statement") or {}),
        "balance_sheet": copy.deepcopy(snapshot.get("balance_sheet") or {}),
        "cash_flow": copy.deepcopy(snapshot.get("cash_flow") or {}),
        "units": copy.deepcopy(snapshot.get("units") or {}),
        "suppliers": copy.deepcopy(snapshot.get("suppliers") or {}),
        "supplier_evidence": copy.deepcopy(snapshot.get("supplier_evidence") or {}),
        "ops": copy.deepcopy(snapshot.get("ops") or {}),
        "budget_left": snapshot.get("budget_left"),
        "competitive_advantage": copy.deepcopy(snapshot.get("competitive_advantage") or {}),
        "kpi_contributions": copy.deepcopy(snapshot.get("kpi_contributions") or []),
    }


def _round_budget(block: dict[str, Any], round_number: int, firm: Any) -> float:
    grant = float(((block.get("constants") or {}).get("finance") or {}).get(
        "transformation_budget_per_round", 0.0) or 0.0)
    total = int((block.get("meta") or {}).get("rounds") or 0)
    return float(firm.budget_left) + (grant if (not total or round_number <= total) else 0.0)


def _stakeholder_strip(block: dict[str, Any], record: dict[str, Any] | None, firm: Any,
                       team_names: dict[str, str], *, open_budget: float | None = None,
                       round_number: int = 1) -> list[dict[str, Any]]:
    k = record["kpis"] if record else firm.baseline_kpis
    share = record["share"] if record else firm.start_share
    start_shares = _start_shares(block, firm)
    start_demand = _start_demand_by_segment(block, firm)
    open_budget = _round_budget(block, round_number, firm) if open_budget is None else float(open_budget)
    segments = []
    for seg in block["segments"]:
        segments.append({
            "key": seg["key"], "name": seg["name"],
            "share": (record["shares"].get(seg["key"], 0.0) if record
                      else start_shares.get(seg["key"], firm.start_share)),
            "demand": ((record.get("demand_by_segment") or {}).get(seg["key"], 0.0) if record
                       else start_demand.get(seg["key"], 0.0)),
        })
    supplier_rows = []
    if record:
        for key, row in record["suppliers"].items():
            supplier_rows.append({
                "key": key, "capacity": row["capacity"], "allocation": row["allocation"],
                "want": row["want"], "allocation_share": row["allocation_share"],
                "tight": row["tight"], "price_multiplier": row["price_multiplier"],
                "scarcity_premium": row["scarcity_premium"], "standing": row["standing"],
            })
    units = []
    if record:
        for key, row in record["units"].items():
            units.append({
                "key": key,
                "name": ((block.get("unit_groups") or {}).get(key) or {}).get("name") or key.replace("_", " ").title(),
                "adoption": row["adoption"], "workaround_share": row["workaround_share"],
                "potential": row["potential"], "available": row["available"],
                "stalled": row["stalled"], "unused": row["unused"],
                "trust": row["trust"], "fatigue": row["fatigue"],
                "change_load": row["change_load"], "change_capacity": row["change_capacity"],
            })
    else:
        for key, unit in block["unit_groups"].items():
            units.append({
                "key": key, "name": unit.get("name", key.replace("_", " ").title()),
                "adoption": 0.0, "workaround_share": 1.0, "potential": 0.0, "available": 0.0,
                "stalled": 0.0, "unused": 0.0, "trust": 0.5, "fatigue": 0.0,
                "change_load": 0.0, "change_capacity": unit["change_capacity"],
            })
    statements = record or {}
    bs = statements.get("balance_sheet") or {}
    if record:
        owners_status = (
            ("Survival warning: emergency debt in use · "
             if record.get("survival_warning") else "")
            + f"Cash ${bs.get('cash', 0.0):.2f}M · Round {record['round']} budget left "
            + f"${record.get('budget_left', 0.0):.2f}M"
        )
        owners_metrics = [
            {"key": "revenue", "label": f"Revenue in round {record['round']}",
             "value": record.get("revenue", 0.0), "text": f"${record.get('revenue', 0.0):.2f}M"},
            {"key": "op_margin", "label": f"Operating margin in round {record['round']}",
             "value": k["op_margin"], "text": f"{k['op_margin'] * 100:.1f}%"},
            {"key": "cash", "label": f"Cash after round {record['round']}",
             "value": bs.get("cash", 0.0), "text": f"${bs.get('cash', 0.0):.2f}M"},
            {"key": "equity", "label": f"Equity after round {record['round']}",
             "value": bs.get("equity", 0.0), "text": f"${bs.get('equity', 0.0):.2f}M"},
            {"key": "budget_last_closed", "label": f"Budget left after round {record['round']}",
             "value": record.get("budget_left", 0.0), "text": f"${record.get('budget_left', 0.0):.2f}M"},
            {"key": "budget_available", "label": "Budget available this round",
             "value": open_budget, "text": f"${open_budget:.2f}M"},
        ]
    else:
        owners_status = f"Statements start after round 1 · Budget available ${open_budget:.2f}M"
        owners_metrics = [
            {"key": "revenue", "label": "Revenue", "value": 0.0, "text": "After round 1"},
            {"key": "op_margin", "label": "Baseline operating margin", "value": k["op_margin"],
             "text": f"{k['op_margin'] * 100:.1f}%"},
            {"key": "cash", "label": "Cash", "value": 0.0, "text": "After round 1"},
            {"key": "equity", "label": "Equity", "value": 0.0, "text": "After round 1"},
            {"key": "budget_available", "label": "Budget available this round",
             "value": open_budget, "text": f"${open_budget:.2f}M"},
        ]
    return [
        {
            "key": "customers", "label": "Customers", "status": f"Share {share * 100:.1f}% · Fill {k['fill'] * 100:.0f}%",
            "metrics": [
                {"key": "share", "label": "Share of segment demand", "value": share, "text": f"{share * 100:.1f}%"},
                {"key": "fill", "label": "Orders filled", "value": k["fill"], "text": f"{k['fill'] * 100:.0f}%"},
                {"key": "on_time", "label": "On-time delivery", "value": k["on_time"], "text": f"{k['on_time'] * 100:.0f}%"},
                {"key": "nps", "label": "Customer advocacy", "value": k["nps"], "text": f"{k['nps']:.0f}"},
                {"key": "churn", "label": "Churn", "value": k["churn"], "text": f"{k['churn'] * 100:.1f}%"},
            ],
            "segments": segments,
        },
        {
            "key": "suppliers", "label": "Suppliers", "status": f"Supply fill {k['supplier_fill'] * 100:.0f}%",
            "metrics": [
                {"key": "supplier_fill", "label": "Materials received vs ordered", "value": k["supplier_fill"],
                 "text": f"{k['supplier_fill'] * 100:.0f}%"},
                {"key": "ap_match", "label": "Invoice processing and controls" if block.get(operations.SETTING) == operations.CONTROL_PROFILE else "Invoice match", "value": k["ap_match"], "text": f"{k['ap_match'] * 100:.0f}%"},
            ],
            "suppliers": supplier_rows,
        },
        {
            "key": "employees", "label": "Employees", "status": f"Trust {k['trust'] * 100:.0f}% · Turnover {k['turnover'] * 100:.1f}%",
            "metrics": [
                {"key": "trained", "label": block["kpis"]["trained"]["name"] if block.get(operations.TRAINED_USE) else "Trained coverage", "value": k["trained"], "text": f"{k['trained'] * 100:.0f}%"},
                {"key": "turnover", "label": "Turnover", "value": k["turnover"], "text": f"{k['turnover'] * 100:.1f}%"},
                {"key": "trust", "label": "Trust", "value": k["trust"], "text": f"{k['trust'] * 100:.0f}%"},
                {"key": "change_health", "label": "Change health", "value": k["change_health"],
                 "text": f"{k['change_health'] * 100:.0f}%"},
            ],
        },
        {
            "key": "internal_units", "label": "Internal units", "status": "Capability adoption across the value chain",
            "metrics": [{"key": "units", "label": "Units using new ways of working", "value": len(units),
                         "text": f"{len(units)} units"}],
            "units": units,
        },
        {
            "key": "owners_board", "label": "Owners and board",
            "status": owners_status,
            "metrics": owners_metrics,
        },
        {
            "key": "regulators_community", "label": "Regulators and community",
            "status": f"Data quality {k['dq_index'] * 100:.0f}%",
            "metrics": [
                {"key": "dq_index", "label": "Data quality index", "value": k["dq_index"], "text": f"{k['dq_index'] * 100:.0f}%"},
                {"key": "compliance", "label": "Supplier compliance evidence",
                 "value": (record or {}).get("supplier_evidence", {}).get("compliance", 0.0),
                 "text": f"{(record or {}).get('supplier_evidence', {}).get('compliance', 0.0) * 100:.0f}%"},
                {"key": "uptime", "label": "System uptime", "value": k["uptime"], "text": f"{k['uptime'] * 100:.1f}%"},
            ],
        },
    ]


UNIT_KPI_KEYS: dict[str, tuple[str, ...]] = {
    "inbound_logistics": ("inventory_accuracy", "inventory_turns"),
    "operations": ("yield", "cost_kwh"),
    "outbound_logistics": ("on_time", "fill"),
    "sales_marketing": ("revenue_growth", "share", "churn"),
    "service": ("nps",),
    "procurement": ("supplier_fill", "ap_match"),
    "technology": ("uptime", "dq_index"),
    "human_resources": ("trained", "turnover", "trust", "change_health"),
    "finance": ("op_margin", "close_days", "forecast_accuracy"),
}


def _stakeholder_metrics(block: dict[str, Any], record: dict[str, Any], firm: Any, *, opening: bool = False) -> dict[str, Any]:
    k = record.get("kpis") or firm.baseline_kpis
    share = firm.start_share if opening else float(record.get("share", firm.start_share))
    units = record.get("units") or {}
    unit_rows = list(units.values()) if isinstance(units, dict) else []
    unit_adoption = sum(float(row.get("adoption", 0.0) or 0.0) for row in unit_rows) / len(unit_rows) if unit_rows else 0.0
    unit_trust = sum(float(row.get("trust", 0.0) or 0.0) for row in unit_rows) / len(unit_rows) if unit_rows else None
    suppliers = record.get("suppliers") or {}
    supplier_rows = list(suppliers.values()) if isinstance(suppliers, dict) else []
    supplier_standing = sum(float(row.get("standing", 0.0) or 0.0) for row in supplier_rows) / len(supplier_rows) if supplier_rows else None
    evidence = record.get("supplier_evidence") or {}
    balance = record.get("balance_sheet") or {}
    return {
        "customers": {
            "share": share, "fill": k.get("fill"), "on_time": k.get("on_time"),
            "nps": k.get("nps"), "churn": k.get("churn"),
        },
        "suppliers": {
            "supplier_fill": k.get("supplier_fill"), "ap_match": k.get("ap_match"),
            "standing": supplier_standing,
        },
        "employees": {
            "trained": k.get("trained"), "turnover": k.get("turnover"),
            "trust": k.get("trust"), "change_health": k.get("change_health"),
        },
        "internal_units": {"adoption": unit_adoption, "trust": unit_trust},
        "owners_board": {
            "revenue": record.get("revenue"), "op_margin": k.get("op_margin"),
            "operating_profit": record.get("operating_profit"),
            "cash": balance.get("cash"), "equity": balance.get("equity"),
            "budget_left": record.get("budget_left"),
        },
        "regulators_community": {
            "dq_index": k.get("dq_index"),
            "compliance": (evidence or {}).get("compliance", 0.0),
            "uptime": k.get("uptime"),
        },
    }


def _stakeholder_history(block: dict[str, Any], firm: Any, history: list[tuple[int, dict[str, Any]]]) -> list[dict[str, Any]]:
    opening = firm.baseline_snapshot or {"kpis": firm.baseline_kpis, "units": {}, "suppliers": {}, "balance_sheet": {}}
    rows = [{"round": 0, "metrics": _stakeholder_metrics(block, opening, firm, opening=True)}]
    for round_no, record in history:
        rows.append({"round": int(round_no), "metrics": _stakeholder_metrics(block, record, firm)})
    return rows


def _unit_kpi_report(block: dict[str, Any], firm: Any, record: dict[str, Any] | None) -> list[dict[str, Any]]:
    current = record if isinstance(record, dict) and record else (firm.baseline_snapshot or {})
    values = current.get("kpis") or firm.baseline_kpis
    indices = current.get("kpi_indices") or firm.baseline_score.get("kpi_indices") or {}
    specs = block.get("kpis") or {}
    rows: list[dict[str, Any]] = []
    for unit_key, unit in (block.get("unit_groups") or {}).items():
        kpis = []
        for kpi_key in UNIT_KPI_KEYS.get(unit_key, ()):
            spec = specs.get(kpi_key)
            if not spec or kpi_key not in values or values[kpi_key] is None:
                continue
            raw = float(values[kpi_key])
            high = float(spec["high"])
            relative = spec.get("relative")
            if relative == "revenue":
                target = firm.start_revenue * high
            elif relative == "share":
                target = firm.start_share * high
            else:
                target = high
            higher = bool(spec.get("higher_is_better", True))
            kpis.append({
                "key": kpi_key, "name": spec.get("name", kpi_key),
                "raw": raw, "target": target, "index": indices.get(kpi_key),
                "higher_is_better": higher, "relative": relative,
                "on_target": raw >= target if higher else raw <= target,
            })
        rows.append({"key": unit_key, "name": unit.get("name", unit_key.replace("_", " ").title()), "kpis": kpis})
    return rows


def _alignment_details(record, key, meta, labels):
    """Specialists use the closed process result in place of a capability bonus."""
    alignment = meta.get("alignment", {})
    result = dict(objective=labels.get(alignment.get("objective")),
                  blocked=alignment.get("blocked"), gains=alignment.get("gains", {}))
    processes = record.get("processes")
    if not processes or key not in (*process_rules.CRM, process_rules.MES):
        return result

    if key in process_rules.CRM:
        if record[implementation.STATE]["books"]["orders"]["owner"] != key:
            return result
        objective = process_rules.INTIMACY
        outcome = processes["renewals"]
        result["process"] = dict(cases=outcome["used"] // process_rules.CASE_MINUTES,
                                 minutes=outcome["used"])
        if "customers" in record:
            offered = {row["prior_order"] for row in record["customers"]["activity"] if row["prior_order"]}
            result["process"]["agreement_cases"] = sum(
                row["order"] in offered and row["resolved"] > 0 for row in outcome["queue"]
            )
    else:
        objective = "operational_excellence"
        outcome = processes["schedule"]
        result["process"] = dict(changeovers=outcome["before"] - outcome["after"],
                                 minutes=outcome["saved_minutes"])
    if objective in record["objectives"]:
        result["objective"] = labels.get(objective)
    result["blocked"] = outcome["blocked"]
    return result


def build_competition_view(content: dict[str, Any], *, teams: list[Any], current_team: Any,
                           rows: list[Any], prior: Any, round_number: int,
                           commands: list[dict[str, Any]], strategies_by_id: dict[int, str],
                           strategy_labels: dict[int, str], pending_strategy: str,
                           pending_objectives: list[str] | None, completed: bool = False) -> dict[str, Any]:
    """Assemble the additive `competition` payload for the student transformation view."""
    current_key = str(current_team.id)
    team_names = {str(row.id): row.name for row in teams}
    _, section = _config_section(content, teams, strategies_by_id, round_number, prior)
    block = section.pack  # Use the same segment volumes as the running market.
    firm = next((team for team in section.teams if team.key == current_key), None)
    if firm is None:
        raise DecisionError("No operating records for this team")

    through = round_number if completed else round_number - 1
    closed_rows = sorted((r for r in rows if 0 < int(r.round) <= through), key=lambda r: int(r.round))
    # Reconstruct the same standings for older closes without changing stored results.
    series = {}
    standings = {}
    for row in closed_rows:
        for key, result in (row.results or {}).items():
            if isinstance(result, dict) and isinstance(result.get("record"), dict):
                series.setdefault(key, []).append(result["record"])
        standings[int(row.round)] = competition_scoring.standings(series)
    history = []
    for row in closed_rows:
        result = (row.results or {}).get(current_key)
        if isinstance(result, dict) and isinstance(result.get("record"), dict):
            history.append((int(row.round), {**result["record"], **standings[int(row.round)][current_key]}))
    inherited = [(r["round"], r) for r in content.get("_legacy_records", {}).get(current_key, [])]
    previous = inherited[-1][1] if inherited else None
    latest = history[-1][1] if history else None

    baseline = _baseline_view(block, firm)
    # Industry board: teams + incumbents with differentiated starting and current shares.
    latest_records = {int(key): rows[-1] for key, rows in content.get("_legacy_records", {}).items()}
    for row in closed_rows:
        for key, result in (row.results or {}).items():
            if isinstance(result, dict) and isinstance(result.get("record"), dict):
                latest_records[int(key)] = {**result["record"], **standings[int(row.round)][key]}
    board = []
    def _segment_rows(actor, record: dict[str, Any] | None) -> list[dict[str, Any]]:
        offers_runtime = (record or {}).get("segment_offers") or {}
        rows = []
        for seg in block["segments"]:
            sk = seg["key"]
            if record is not None:
                share = float((record.get("shares") or {}).get(sk, 0.0))
                runtime_offer = offers_runtime.get(sk) or {}
                presence = float(runtime_offer.get("presence", 1.0))
                price_position = runtime_offer.get("price_position") or "mid"
                exclusive = bool(runtime_offer.get("exclusive", False))
            else:
                share = float((getattr(actor, "start_shares", None) or {}).get(sk)
                              or (getattr(actor, "share_history", None) or {}).get(sk, [0.0])[0])
                offer = (getattr(actor, "segment_offers", None) or {}).get(sk) or {}
                presence = float(offer.get("presence", 1.0))
                price_offset = float(offer.get("price_offset", 0.0))
                price_position = "value" if price_offset < -0.02 else "premium" if price_offset > 0.02 else "mid"
                exclusive = bool(offer.get("exclusive", False))
            rows.append({
                "key": sk, "name": seg.get("name", sk), "share": share, "presence": presence,
                "price_position": price_position, "exclusive": exclusive,
            })
        return rows

    for team in section.teams:
        team_id = int(team.key) if team.key.isdigit() else team.key
        record = latest_records.get(team_id)
        profile = COMPANY_OPENING_PROFILES.get(team.opening_profile or "") or {}
        board.append({
            "key": team.key, "team_id": team_id,
            "name": team_names.get(team.key, team.name),
            "kind": "team", "is_current_team": team.key == current_key,
            "strategy": team.strategy,
            "strategy_label": strategy_labels.get(team_id, team.strategy) if isinstance(team_id, int) else team.strategy,
            "firm_score": record["firm_score"] if record else team.baseline_score["firm_score"],
            "cumulative_score": record.get("cumulative_score") if record else None,
            "round_rank": record.get("round_rank") if record else None,
            "rank": record["rank"] if record else (team.baseline_snapshot or {}).get("rank"),
            "competitive_advantage": record["competitive_advantage"] if record else (team.baseline_snapshot or {}).get("competitive_advantage"),
            "perspectives": record["perspectives"] if record else team.baseline_score["perspectives"],
            "share": record["share"] if record else team.start_share,
            "start_share": team.start_share,
            "revenue": record.get("revenue") if record else team.start_revenue,
            "op_margin": record["kpis"]["op_margin"] if record else team.baseline_kpis.get("op_margin"),
            "attributes": record["customer_attributes"] if record else team.attributes,
            "opening_profile": team.opening_profile or None,
            "opening_label": profile.get("label", ""),
            "segments": _segment_rows(team, record),
        })
    for incumbent in section.incumbents:
        current_share = _weighted_share(incumbent.share_history, block, index=None)
        start_share = _weighted_share(incumbent.share_history, block, index=0)
        incumbent_record = {
            "shares": {
                seg["key"]: float((incumbent.share_history.get(seg["key"]) or [incumbent.start_share])[-1])
                for seg in block["segments"]
            }
        }
        board.append({
            "key": incumbent.key, "name": incumbent.name, "kind": "incumbent",
            "is_current_team": False, "strategy": None, "strategy_label": "Incumbent",
            "firm_score": None, "rank": None, "competitive_advantage": None,
            "perspectives": None, "share": current_share, "start_share": start_share,
            "revenue": None, "op_margin": None,
            "opening_profile": None, "opening_label": "Incumbent offer",
            "attributes": dict(incumbent.attributes),
            "segments": _segment_rows(incumbent, incumbent_record),
        })

    # Strategy/objective fit view (causal feedback, not a separate scorecard weight).
    effective_strategy = pending_strategy or (strategies_by_id.get(current_team.id) if hasattr(current_team, "id") else None) \
        or firm.strategy or "cost_leadership"
    if latest and latest.get("strategy"):
        current_strategy_key = latest["strategy"]
    else:
        current_strategy_key = strategies_by_id.get(current_team.id, firm.strategy)
    effective_strategy = pending_strategy or current_strategy_key
    strategy_spec = block["strategies"].get(effective_strategy, {})
    if pending_objectives is not None:
        selected_objectives = list(pending_objectives)
    elif latest and latest.get("objectives"):
        selected_objectives = list(latest["objectives"])
    else:
        selected_objectives = list(firm.objectives)
    fits = [float((strategy_spec.get("objective_fit") or {}).get(obj, 0.0)) for obj in selected_objectives]
    if fits:
        mean_fit = sum(fits) / len(fits)
        coherence = max(0.0, min(1.0, mean_fit * (1.0 - 0.12 * (len(fits) - 1))))
    else:
        mean_fit = 0.0
        coherence = 0.0
    objective_labels = {row["key"]: row["label"] for row in content["objectives"]["selectable"]}
    strategy_fit = {
        "strategy": effective_strategy,
        "strategy_name": strategy_spec.get("name", effective_strategy.replace("_", " ").title()),
        "objectives": [
            {"key": obj, "name": objective_labels.get(obj, obj.replace("_", " ").title()),
             "fit": float((strategy_spec.get("objective_fit") or {}).get(obj, 0.0))}
            for obj in selected_objectives
        ],
        "objective_coherence": coherence,
        "mean_fit": mean_fit,
        "note": ("Your objectives fit this strategy." if coherence >= 0.65 else
                 "These objectives pull away from your declared strategy and will weaken capability adoption."),
        "objective_catalog": [
            {"key": row["key"], "name": row["label"],
             "description": row.get("why") or row.get("focus") or "",
             "fit": float((strategy_spec.get("objective_fit") or {}).get(row["key"], 0.0))}
            for row in content["objectives"]["selectable"]
        ],
        "strategy_catalog": [
            {"key": key, "name": row.get("name", key.replace("_", " ").title()),
             "summary": ((content["display"].get("strategy_notes") or {}).get(key) or {}).get("summary", ""),
             "objective_fit": dict(row.get("objective_fit") or {})}
            for key, row in block["strategies"].items()
        ],
    }

    history_payload = []
    company_total = 0.0
    for round_no, record in history:
        card = scorecard_weights.company_card(record, block["perspectives"])
        company_total += card["score"]
        history_payload.append({
            "company_scorecard": {**card, "cumulative": company_total / (len(history_payload) + 1)},
            "round": round_no,
            "firm_score": record.get("firm_score"),
            "rank": record.get("rank"),
            "round_rank": record["round_rank"],
            "cumulative_score": record["cumulative_score"],
            "competitive_advantage": record.get("competitive_advantage"),
            "weight_effect": (record.get("bridges") or {}).get("score", {}).get("weight_effect"),
            "perspective_weights": record.get("perspective_weights", block["perspectives"]),
            "perspectives": record.get("perspectives"),
            "kpis": record.get("kpis"),
            "kpi_indices": record.get("kpi_indices"),
            "revenue": record.get("revenue"),
            "operating_profit": record.get("operating_profit"),
            "share": record.get("share"),
            "survival_warning": record.get("survival_warning"),
            "income_statement": record.get("income_statement"),
            "balance_sheet": record.get("balance_sheet"),
            "cash_flow": record.get("cash_flow"),
        })

    latest_payload = None
    if latest is not None:
        latest_payload = {
            "round": latest.get("round"),
            "firm_score": latest.get("firm_score"),
            "rank": latest.get("rank"),
            "round_rank": latest["round_rank"],
            "cumulative_score": latest["cumulative_score"],
            "competitive_advantage": latest.get("competitive_advantage"),
            "perspective_weights": latest.get("perspective_weights", block["perspectives"]),
            "perspectives": latest.get("perspectives"),
            "kpis": latest.get("kpis"),
            "kpi_indices": latest.get("kpi_indices"),
            "income_statement": latest.get("income_statement"),
            "balance_sheet": latest.get("balance_sheet"),
            "cash_flow": latest.get("cash_flow"),
            "bridges": latest.get("bridges"),
            "explanations": latest.get("explanations", latest.get("bridges")),
            "diagnostics": explain.diagnostics(block, latest),
            "units": latest.get("units"),
            "suppliers": latest.get("suppliers"),
            "customer_attributes": latest.get("customer_attributes"),
            "supplier_evidence": latest.get("supplier_evidence"),
            "capabilities": latest.get("capabilities"),
            **({"alignment": [
                dict(product=block["options"][key]["name"],
                     **(dict(family=meta["family"], priority=meta["priority"],
                             multiplier=meta["combined_mult"])
                        if "priority" in meta else {}),
                     **_alignment_details(latest, key, meta, objective_labels))
                for key, meta in latest["option_meta"].items()
                if (implementation.visible(latest, key) if block.get(operations.FAMILY_PRIORITIES)
                    else meta["offer"] and block["options"][key].get("objective_fit"))
            ]} if block.get(operations.STRATEGIC_ALIGNMENT) else {}),
            "cap_offer": latest.get("cap_offer"),
            "cap_sources": latest.get("cap_sources"),
            "coherence": latest.get("coherence"),
            "strategy_coherence": latest.get("strategy_coherence"),
            "in_flight": latest.get("in_flight"),
            "live_option_costs": latest.get("live_option_costs"),
            "decision_trace": latest.get("decision_trace"),
            "value_ledger": latest.get("value_ledger"),
            "programs_active": latest.get("programs_active"),
            "external_effects": latest.get("external_effects"),
            "budget_left": latest.get("budget_left"),
            "survival_warning": latest.get("survival_warning"),
            "ops": latest.get("ops"),
            "share": latest.get("share"),
            "revenue": latest.get("revenue"),
            "operating_profit": latest.get("operating_profit"),
        }

        if "planning" in latest.get("operating_value", {}):
            from .joint_planning import summary
            latest_payload["planning"] = summary(latest, block, objective_labels)

    # Multi-firm trend series for the dashboard: opening position plus every closed round.
    # Firm index is only defined for student teams; market share also covers incumbents.
    closed_rounds = [int(row.round) for row in closed_rows]
    score_trend: list[dict[str, Any]] = []
    share_trend: list[dict[str, Any]] = []
    for team in section.teams:
        team_id = int(team.key) if str(team.key).isdigit() else team.key
        team_meta = {
            "key": team.key,
            "team_id": team_id,
            "name": team_names.get(team.key, team.name),
            "kind": "team",
            "is_current_team": team.key == current_key,
            "strategy": team.strategy,
            "strategy_label": strategy_labels.get(team_id, team.strategy) if isinstance(team_id, int) else team.strategy,
            "opening_profile": team.opening_profile or None,
        }
        opening_share = _weighted_share(team.share_history, block, index=0)
        score_points = [{
            "round": 0,
            "firm_score": team.baseline_score.get("firm_score"),
            "rank": None,
            "share": opening_share,
        }]
        share_points = [{"round": 0, "share": opening_share}]
        for index, row in enumerate(closed_rows, start=1):
            result = (row.results or {}).get(str(team.key))
            record = result.get("record") if isinstance(result, dict) else None
            if not isinstance(record, dict):
                continue
            # Use the same base-unit-weighted share definition as the industry board,
            # so every actor's line closes to 1.0 on each stored round.
            share_value = _weighted_share(team.share_history, block, index=index)
            score_points.append({
                "round": int(row.round),
                "firm_score": record.get("firm_score"),
                **standings[int(row.round)][str(team.key)],
                "share": share_value,
            })
            share_points.append({"round": int(row.round), "share": share_value})
        score_trend.append({**team_meta, "points": score_points})
        share_trend.append({**team_meta, "points": share_points})
    for incumbent in section.incumbents:
        points = [{"round": 0, "share": _weighted_share(incumbent.share_history, block, index=0)}]
        for index, round_no in enumerate(closed_rounds, start=1):
            points.append({"round": int(round_no), "share": _weighted_share(incumbent.share_history, block, index=index)})
        share_trend.append({
            "key": incumbent.key,
            "team_id": None,
            "name": incumbent.name,
            "kind": "incumbent",
            "is_current_team": False,
            "strategy": None,
            "strategy_label": "Incumbent",
            "opening_profile": None,
            "points": points,
        })

    training = {}
    if block.get(operations.SETTING) == operations.CONTROL_PROFILE:
        from .training_audience import effective_share
        training = {"training_coverage": {
            option.key: effective_share(option, firm.train_existing_targets)
            for option in firm.options.values()
        }}

    return {
        **training,
        **({operations.TRAINED_USE: True} if block.get(operations.TRAINED_USE) else {}),
        "enabled": True,
        "round": round_number,
        "total_rounds": int(block["meta"]["rounds"]),
        "team_key": current_key,
        "closed_rounds": closed_rounds,
        **score_evidence.project(section, firm, inherited + history if history else []),
        "history_quarters": len(inherited),
        "score_trend": score_trend,
        "share_trend": share_trend,
        "scorecard": {
            "weights": next((c["weights"] for c in commands if c.get("op") == "model_bsc"),
                            firm.bsc or {k: round(v * 100) for k, v in block["perspectives"].items()}),
            "minimum": scorecard_weights.MIN_WEIGHT,
            "maximum": scorecard_weights.MAX_WEIGHT,
            "lock_round": scorecard_weights.LOCK_ROUND,
            "locked": completed or not 1 <= round_number < scorecard_weights.LOCK_ROUND,
        },
        "common_yardstick": {
            "perspectives": block["perspectives"],
            "note": "Each perspective counts 25% for competition. Team weights apply only to the company scorecard.",
        },
        "baseline": baseline,
        "industry_board": board,
        "stakeholder_strip": _stakeholder_strip(
            block, latest or previous, firm, team_names,
            open_budget=firm.budget_left if completed else _round_budget(block, round_number, firm), round_number=round_number,
        ),
        "stakeholder_history": _stakeholder_history(block, firm, history),
        "unit_kpis": _unit_kpi_report(block, firm, latest or previous),
        "payables": {
            **({"register": invoice_register.view(firm, round_number, commands)} if firm.register else {}),
            **({"support_base": block["constants"]["support"]["base_hours"],
                "workspace": workspace.manifest(firm, latest or previous)}
               if block.get(operations.SETTING) == operations.CONTROL_PROFILE else {}),
            **({"implementations": implementation.view(firm, commands, history, round_number)} if block.get(implementation.SETTING) else {}),
            **({"portfolio": portfolio.project(latest, firm, block)} if block.get(portfolio.SETTING) else {}),
            "periods": [r["payables"] for _, r in inherited + history if r.get("payables")],
            "policy": next((cmd["choice"] for cmd in commands if cmd.get("op") == "model_ap_policy"),
                           firm.ap_policy),
        } if firm.ap_version else None,
        "latest": latest_payload,
        "history": history_payload,
        "strategy_fit": strategy_fit,
        "objective_catalog": strategy_fit["objective_catalog"],
        "strategy_catalog": strategy_fit["strategy_catalog"],
        "segments": [{"key": seg["key"], "name": seg["name"], "base_units": seg["base_units"]} for seg in block["segments"]],
        "suppliers": [{"key": row["key"], "name": row["name"], "capacity_share": row["capacity_share"]}
                      for row in block["suppliers"]["list"]],
        "unit_keys": list(block["unit_groups"]),
        "option_names": {key: row.get("name", key) for key, row in content["options"].items()},
        "kpi_names": {key: spec.get("name", key) for key, spec in block["kpis"].items()},
        "kpi_perspectives": {key: spec.get("perspective", "") for key, spec in block["kpis"].items()},
        "unit_names": {key: row.get("name", key) for key, row in block["unit_groups"].items()},
        "strategy_rules": dict(block["constants"]["strategy"]),
        "objective_rules": dict(block["constants"]["objectives"]),
    }
