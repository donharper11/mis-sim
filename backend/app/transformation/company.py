"""Starting-estate and industry-board views for the transformation model.

Every team runs a rival battery company from the same inherited baseline. This module turns
the pack's baseline content and the model's starting constants into student-facing views;
the numbers stay derived from the pack, not duplicated in the UI.
"""

from __future__ import annotations

from typing import Any

from app.api.words import humanize
from app.transformation.present import dollar_text, format_measure, whole_dollars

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
    if start is None or best is None:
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


def _kpi_rows(content: dict[str, Any]) -> list[dict[str, Any]]:
    scoring = content["scoring"]
    measures = content["display"]["measures"]
    perspectives = content["display"]["perspectives"]
    rows = []
    for key, spec in scoring["kpis"].items():
        if key in _HIDDEN_BASELINE_KPIS or spec["start"] is None:
            continue
        rows.append({
            "key": key,
            "name": measures[key]["name"],
            "value": format_measure(measures[key], spec["start"]),
            "best": format_measure(measures[key], spec["best"]) if spec.get("best") is not None else None,
            "pct": _kpi_pct(spec),
            "perspective": perspectives[spec["perspective"]],
        })
    return rows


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
) -> dict[str, Any]:
    """The inherited company every rival starts with (design/10 §2, design/09 S37/S38)."""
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
    assets = [dict(item) for item in baseline["assets"]]
    applications = [dict(item) for item in assets if item.get("category") in {"Applications", "Collaboration", "Data"}]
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
    perspective_rows = [
        {
            "key": key,
            "name": display["perspectives"][key],
            "weight": float(weight),
            "weight_text": f"{float(weight) * 100:.0f}%",
        }
        for key, weight in scoring["perspectives"].items()
    ]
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
        "financials": _financial_rows(content),
        "kpis": _kpi_rows(content),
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
            "firm_score": firm,
            "firm_score_text": _percent(float(firm)) if isinstance(firm, (int, float)) else None,
            "rank": None,
            "status": "Round result" if record is not None else "Baseline",
        })

    ranked = sorted([row for row in companies if isinstance(row["firm_score"], (int, float))],
                    key=lambda row: (-float(row["firm_score"]), row["team_id"]))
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
