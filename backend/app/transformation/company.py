"""Starting-estate and industry-board views for the transformation model.

Every team runs a rival battery company from the same inherited baseline. This module turns
the pack's baseline content and the model's starting constants into student-facing views;
the numbers stay derived from the pack, not duplicated in the UI.
"""

from __future__ import annotations

from typing import Any

from app.api.words import humanize
from app.transformation.present import dollar_text, format_measure, whole_dollars
from app.transformation.score import score_record

# K23 (data quality index) starts hidden: Data hub shows symptoms until an audit.
_HIDDEN_BASELINE_KPIS = {"DQ_index"}


def _percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def rival_company_names(content: dict[str, Any], count: int) -> list[str]:
    """The first `count` fictional rival names from the pack, with a safe fallback."""
    names = list(content["display"]["rival_companies"])
    while len(names) < count:
        names.append(f"Rival Company {len(names) + 1}")
    return names[:count]


def _financial_rows(content: dict[str, Any]) -> list[dict[str, str]]:
    scoring = content["scoring"]
    measures = content["display"]["measures"]

    def measure(key: str) -> str:
        return format_measure(measures[key], scoring["kpis"][key]["start"])

    # Price and material cost are $M per MWh in the model; 1 MWh = 1,000 kWh.
    price = content["market"]["price0"] * 1000
    material = content["plant"]["material_cost0"] * 1000
    return [
        {"key": "revenue", "label": measures["revenue"]["name"], "text": measure("revenue")},
        {"key": "op_margin", "label": measures["op_margin"]["name"], "text": measure("op_margin")},
        {"key": "cost_kwh", "label": measures["K3_cost_kwh"]["name"], "text": measure("K3_cost_kwh")},
        {"key": "budget", "label": "Transformation budget each round", "text": dollar_text(whole_dollars(content["budget_per_round"]))},
        {"key": "plant_capacity", "label": "Plant capacity", "text": f"{content['plant']['capacity0']:.0f} MWh a round"},
        {"key": "unit_run_cost", "label": "Unit running cost", "text": f"{dollar_text(whole_dollars(content['unit_costs']['base']))} a round"},
        {"key": "price", "label": "Market price", "text": f"${price:.0f} per kWh"},
        {"key": "material_cost", "label": "Material cost", "text": f"${material:.0f} per kWh"},
    ]


def _kpi_pct(spec: dict[str, Any]) -> int | None:
    """How far the opening value already sits towards its full-marks target (0-100)."""
    start = spec.get("start")
    best = spec.get("best")
    scale = spec.get("scale")
    if start is None:
        return None
    if scale == "fraction":
        return max(0, min(100, round(float(start) * 100)))
    if best is None:
        if scale in {"ratio_to_start", "ratio_to_start_lower"}:
            return 100
        return None
    if start == best:
        return 100
    if best > start:
        if float(best) == 0:
            return 0
        return max(1, min(100, round(float(start) / float(best) * 100)))
    if float(start) == 0:
        return 100
    return max(1, min(100, round(float(best) / float(start) * 100)))


def _baseline_kpi_rows(content: dict[str, Any], team_count: int) -> list[dict[str, Any]]:
    scoring = content["scoring"]
    measures = content["display"]["measures"]
    perspectives = content["display"]["perspectives"]
    kpi_units = content["display"].get("kpi_units") or {}
    slots = float(content["market"]["incumbent_slots"])
    level_share = 1.0 / max(1, team_count) / (1.0 + slots)
    rows = []
    for key, spec in scoring["kpis"].items():
        if key in _HIDDEN_BASELINE_KPIS:
            continue
        start = spec.get("start")
        if start is None and key == "K5_share":
            start = level_share
        if start is None:
            continue
        rows.append({
            "key": key,
            "name": measures[key]["name"],
            "value": format_measure(measures[key], start),
            "best": format_measure(measures[key], spec["best"]) if spec.get("best") is not None else None,
            "pct": _kpi_pct({**spec, "start": start}),
            "perspective": perspectives[spec["perspective"]],
            "unit_key": kpi_units.get(key) or "",
        })
    return rows


def _kpi_rows(content: dict[str, Any]) -> list[dict[str, Any]]:
    """Compatibility wrapper: the baseline rows with two teams as the default section."""
    return _baseline_kpi_rows(content, 2)


def _unit_kpi_groups(content: dict[str, Any], kpi_rows: list[dict[str, Any]], unit_labels: dict[str, str]) -> list[dict[str, Any]]:
    display = content["display"]
    codes = display.get("unit_codes") or {}
    groups = []
    for key, row in content["units"].items():
        groups.append({
            "key": key,
            "name": unit_labels.get(key) or humanize(key),
            "code": codes.get(key) or humanize(key)[:2].upper(),
            "headcount": int(row["headcount"]),
            "users": int(row["pool"]),
            "kpis": [kpi for kpi in kpi_rows if kpi.get("unit_key") == key],
        })
    return groups


def _baseline_scorecard(content: dict[str, Any], team_count: int) -> dict[str, Any]:
    scoring = content["scoring"]
    display = content["display"]
    slots = float(content["market"]["incumbent_slots"])
    level_share = 1.0 / max(1, team_count) / (1.0 + slots)
    record = {}
    for key, spec in scoring["kpis"].items():
        start = spec.get("start")
        if start is None and key == "K5_share":
            start = level_share
        if start is not None:
            record[key] = start
    scored = score_record(content, record)
    perspectives = []
    for key, weight in scoring["perspectives"].items():
        score = float(scored["perspectives"].get(key, 0.0))
        perspectives.append({
            "key": key,
            "name": display["perspectives"][key],
            "weight": float(weight),
            "weight_text": f"{float(weight) * 100:.0f}%",
            "score": score,
            "score_text": f"{score * 100:.1f}%",
        })
    firm = float(scored["firm"])
    return {
        "index": firm,
        "index_text": f"{firm * 100:.1f}%",
        "perspectives": perspectives,
    }


def _strategy_kpis(content: dict[str, Any], strategy_key: str, team_count: int) -> list[dict[str, Any]]:
    scoring = content["scoring"]
    measures = content["display"]["measures"]
    perspectives = content["display"]["perspectives"]
    note = (content["display"].get("strategy_notes") or {}).get(strategy_key) or {}
    slots = float(content["market"]["incumbent_slots"])
    level_share = 1.0 / max(1, team_count) / (1.0 + slots)
    rows = []
    for key in note.get("focus") or []:
        spec = scoring["kpis"].get(key)
        if spec is None:
            continue
        start = spec.get("start")
        if start is None and key == "K5_share":
            start = level_share
        rows.append({
            "key": key,
            "name": measures[key]["name"],
            "value": format_measure(measures[key], start) if start is not None else "—",
            "best": format_measure(measures[key], spec["best"]) if spec.get("best") is not None else None,
            "pct": _kpi_pct({**spec, "start": start}),
            "perspective": perspectives[spec["perspective"]],
        })
    return rows


def build_baseline(
    content: dict[str, Any],
    *,
    company: str,
    strategy: str,
    unit_labels: dict[str, str],
    strategy_key: str = "",
    team_count: int = 1,
    opening: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The inherited company every rival starts with (design/10 §2, design/09 S37/S38)."""
    if opening is not None:
        # Match legacy field names to the same simulated opening used by
        # the competitive scorecard, without changing the shared case.
        from app.transformation.competition_runtime import LEGACY_KPI_MAP

        keys = dict(LEGACY_KPI_MAP, revenue="revenue_growth", op_margin="op_margin")
        kpis = dict(content["scoring"]["kpis"])
        for key, measure in keys.items():
            if key in kpis and measure in opening["kpis"]:
                kpis[key] = dict(kpis[key], start=opening["kpis"][measure])
        content = dict(content, scoring=dict(content["scoring"], kpis=kpis))
    baseline = content["baseline"]
    display = content["display"]
    scoring = content["scoring"]
    platform_key = content["use"]["legacy_platform"]
    units = []
    for key, row in content["units"].items():
        units.append({
            "key": key,
            "name": unit_labels.get(key) or humanize(key),
            "headcount": int(row["headcount"]),
            "users": int(row["pool"]),
        })
    data = []
    for key in content["data"]["entities"]:
        shown = display["entities"][key]
        data.append({"key": key, "name": shown["name"], "symptom": shown["symptom"]})
    assets = []
    for item in baseline["assets"]:
        row = dict(item)
        training_units = list(row.get("training_units") or [])
        row["training_units"] = training_units
        row["training_unit_names"] = [unit_labels.get(u) or humanize(u) for u in training_units]
        row["training_pool"] = sum(int(content["units"][u]["pool"]) for u in training_units if u in content["units"])
        row["asset_class"] = row.get("asset_class") or ("application" if row.get("category") in {"Applications"} else "infrastructure")
        row["asset_class_label"] = display.get("asset_classes", {}).get(row["asset_class"], row["asset_class"].title())
        assets.append(row)
    applications = [dict(item) for item in assets if item.get("asset_class") == "application"]
    strategy_note = (display.get("strategy_notes") or {}).get(strategy_key) or {}
    trained = scoring["kpis"].get("K19_trained", {}).get("start")
    trained_value = float(trained) if trained is not None else 0.0
    workforce = {
        "people": sum(row["headcount"] for row in units),
        "system_users": sum(row["users"] for row in units),
        "units": len(units),
        "trained_pct": round(trained_value * 100, 1),
        "trained_text": f"{trained_value * 100:.1f}%",
        "note": "No formal training programs yet: learning is on the job and spreadsheet-based.",
    }
    kpi_rows = _baseline_kpi_rows(content, team_count)
    if opening is None:
        scorecard = _baseline_scorecard(content, team_count)
    else:
        index = opening["firm_score"]
        scorecard = dict(index=index, index_text=_percent(index), perspectives=[])
        for key, weight in content["competition"]["perspectives"].items():
            score = opening["perspectives"][key]
            scorecard["perspectives"].append(dict(
                key=key, name=display["perspectives"][key], weight=weight,
                weight_text=f"{weight:.0%}", score=score, score_text=_percent(score),
            ))
    perspective_rows = scorecard["perspectives"]
    return {
        "company": company,
        "strategy": strategy,
        "strategy_key": strategy_key,
        "strategy_brief": {
            "summary": strategy_note.get("summary") or "",
            "focus": list(strategy_note.get("focus") or []),
        },
        "strategy_kpis": _strategy_kpis(content, strategy_key, team_count),
        "industry": display["industry_label"],
        "headline": baseline["headline"],
        "summary": list(baseline["summary"]),
        "platform": {
            "key": platform_key,
            "label": display["platforms"][platform_key],
            "note": baseline["platform_note"],
        },
        "assets": assets,
        "asset_count": len(assets),
        "applications": applications,
        "units": units,
        "data": data,
        "workforce": workforce,
        "perspectives": perspective_rows,
        "scorecard": scorecard,
        "unit_kpis": _unit_kpi_groups(content, kpi_rows, unit_labels),
        "financials": _financial_rows(content),
        "kpis": kpi_rows,
    }


def build_industry(
    content: dict[str, Any],
    *,
    teams: list[dict[str, Any]],
    current_team_id: int,
    records: dict[int, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """The shared industry: rival teams plus the two non-player incumbent leaders.

    With no closed round every company starts level. Once a round is stored, each team's
    share, revenue and firm score come from its latest record; the incumbents hold the
    remaining share in equal parts (the model gives them one equal attractiveness).
    """
    records = records or {}
    display = content["display"]
    measures = display["measures"]
    slots = float(content["market"]["incumbent_slots"])
    team_count = max(1, len(teams))
    level_share = 1.0 / (team_count * (1.0 + slots))
    revenue_start = content["scoring"]["kpis"]["revenue"]["start"]

    companies = []
    for row in teams:
        team_id = int(row["team_id"])
        record = records.get(team_id)
        if record is not None:
            share = float(record.get("K5_share") or 0.0)
            firm = record.get("firm_score")
            revenue = record.get("revenue")
        else:
            share = level_share
            firm = None
            revenue = revenue_start
        companies.append({
            "team_id": team_id,
            "name": row["name"],
            "is_you": team_id == current_team_id,
            "strategy": row.get("strategy") or "",
            "share": share,
            "share_text": _percent(share),
            "revenue_text": format_measure(measures["revenue"], revenue) if revenue is not None else None,
            "cumulative_score": record.get("cumulative_score") if record else None,
            "firm_score": firm,
            "firm_score_text": _percent(float(firm)) if isinstance(firm, (int, float)) else None,
            "rank": None,
            "status": "Round result" if record is not None else "Baseline",
        })

    ranked = sorted([row for row in companies if isinstance(row["firm_score"], (int, float))],
                    key=lambda row: (records[row["team_id"]]["rank"],) if row["cumulative_score"] is not None
                    else (-float(row["firm_score"]), row["team_id"]))
    for position, row in enumerate(ranked, 1):
        row["rank"] = position
    if ranked:
        companies = sorted(companies, key=lambda row: (row["rank"] is None, row["rank"] or 0, row["team_id"]))

    team_share = sum(row["share"] for row in companies)
    incumbent_share = max(0.0, 1.0 - team_share) / 2.0
    incumbents = [
        {"name": name, "share": incumbent_share, "share_text": _percent(incumbent_share), "status": "Non-player leader"}
        for name in display["incumbents"]
    ]
    return {
        "companies": companies,
        "incumbents": incumbents,
        "company_count": len(companies) + len(incumbents),
        "teams": len(companies),
        "closed_round": True if records else False,
    }
