"""Starting estate and rival-company industry board for the 10-round case."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.transformation.company import build_baseline, build_industry, rival_company_names
from app.transformation.model import check_content, load_content

PACK = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation"
LABELS = {
    "inbound_logistics": "Inbound logistics", "operations": "Operations", "outbound_logistics": "Outbound logistics",
    "sales_marketing": "Sales and marketing", "service": "Service", "finance": "Firm infrastructure (finance)",
    "human_resources": "Human resources", "technology": "Technology", "procurement": "Procurement",
}


def test_pack_carries_rival_names_incumbents_and_estate():
    content = load_content(PACK)
    assert len(content["display"]["rival_companies"]) >= 10
    assert len(set(content["display"]["rival_companies"])) == len(content["display"]["rival_companies"])
    assert len(content["display"]["incumbents"]) == 2
    assert content["display"]["industry_label"]
    assert rival_company_names(content, 3) == content["display"]["rival_companies"][:3]
    names = {item["name"] for item in content["baseline"]["assets"]}
    assert {"Dell PowerEdge servers", "Sage 300", "Microsoft Excel and Access", "SQL Server 2016"} <= names
    assert sum(row["headcount"] for row in content["units"].values()) == 614
    assert sum(row["pool"] for row in content["units"].values()) == 273
    assert sum(row["headcount"] >= row["pool"] for row in content["units"].values()) == len(content["units"])


def test_missing_baseline_or_rivals_refuses_content():
    content = load_content(PACK)
    broken = {**content}
    broken.pop("baseline")
    with pytest.raises(ValueError, match="baseline"):
        check_content(broken)
    broken = {**content, "display": {**content["display"], "rival_companies": ["One"]}}
    with pytest.raises(ValueError, match="rival_companies"):
        check_content(broken)
    broken = {**content, "display": {**content["display"], "strategy_notes": {"cost_leadership": {"summary": "x", "focus": ["K99_missing"]}}}}
    with pytest.raises(ValueError, match="unknown KPI"):
        check_content(broken)
    broken = {**content, "display": {**content["display"], "strategy_notes": {}}}
    with pytest.raises(ValueError, match="strategy_notes"):
        check_content(broken)
    broken = {**content, "display": {**content["display"], "kpi_units": {**content["display"]["kpi_units"], "revenue": "unknown_unit"}}}
    with pytest.raises(ValueError, match="valid unit for revenue"):
        check_content(broken)
    broken = {**content, "display": {**content["display"], "kpi_units": {k: v for k, v in content["display"]["kpi_units"].items() if k != "revenue"}}}
    with pytest.raises(ValueError, match="valid unit for revenue"):
        check_content(broken)
    broken = {**content, "display": {**content["display"], "kpi_units": {**content["display"]["kpi_units"], "K99_missing": "technology"}}}
    with pytest.raises(ValueError, match="unknown KPI"):
        check_content(broken)


def test_baseline_view_uses_the_packs_starting_constants():
    content = load_content(PACK)
    view = build_baseline(content, company="Ampfield Energy", strategy="Cost Leadership", unit_labels=LABELS, team_count=2)
    assert view["company"] == "Ampfield Energy"
    assert view["industry"] == "Battery manufacturing"
    assert view["platform"]["label"] == "Legacy server room"
    assert "no monitoring" in view["platform"]["note"]
    assert view["asset_count"] == len(content["baseline"]["assets"]) == 10
    assert sum(unit["headcount"] for unit in view["units"]) == 614
    assert sum(unit["users"] for unit in view["units"]) == 273
    financials = {row["key"]: row["text"] for row in view["financials"]}
    assert financials["revenue"] == "$15,000,000"
    assert financials["op_margin"] == "5.2%"
    assert financials["budget"] == "$1,500,000"
    assert financials["price"] == "$100 per kWh"
    assert financials["material_cost"] == "$50 per kWh"
    kpis = {row["key"]: row["value"] for row in view["kpis"]}
    assert kpis["K11_yield"] == "88.0%"
    assert kpis["K15_ap_match"] == "70.0%"
    assert "DQ_index" not in kpis  # stays hidden until an audit
    assert [row["name"] for row in view["data"]][:2] == ["Vendor master", "Item master"]
    assert view["workforce"] == {
        "people": 614, "system_users": 273, "units": 9, "trained_pct": 0.0, "trained_text": "0.0%",
        "note": "No formal training programs yet: learning is on the job and spreadsheet-based.",
    }
    assert {row["name"] for row in view["applications"]} == {
        "Microsoft Excel and Access", "Sage 300",
    }
    classed = {row["name"]: row["asset_class"] for row in view["assets"]}
    assert classed["Microsoft Exchange email"] == "infrastructure"
    assert classed["SQL Server 2016"] == "infrastructure"
    assert classed["Microsoft Excel and Access"] == "application"
    assert [(row["key"], row["weight_text"]) for row in view["perspectives"]] == [
        ("financial", "25%"), ("customer", "25%"), ("internal", "25%"), ("learning", "25%"),
    ]
    assert any(row["key"] == "K11_yield" and row["pct"] == 92 and row["best"] == "96.0%" for row in view["kpis"])
    assert kpis["K5_share"] == "16.7%"
    assert len(view["kpis"]) == 21
    scorecard = view["scorecard"]
    assert scorecard["index"] == pytest.approx(0.3377450980392157)
    assert scorecard["index_text"] == "33.8%"
    assert [(p["name"], p["score_text"]) for p in scorecard["perspectives"]] == [
        ("Financial", "100.0%"), ("Customer", "23.3%"), ("Internal", "11.8%"), ("Learning and growth", "0.0%"),
    ]
    assert len(view["unit_kpis"]) == 9
    assert [unit["code"] for unit in view["unit_kpis"]] == ["IL", "OP", "OL", "SM", "SV", "FI", "HR", "TC", "PR"]
    by_unit = {unit["key"]: [kpi["key"] for kpi in unit["kpis"]] for unit in view["unit_kpis"]}
    assert by_unit["operations"] == ["K3_cost_kwh", "K11_yield"]
    assert by_unit["finance"] == ["revenue", "op_margin", "K4_value", "K16_close_days"]
    assert by_unit["service"] == ["NPS", "K10_warranty"]
    assert all(kpi["unit_key"] == unit["key"] for unit in view["unit_kpis"] for kpi in unit["kpis"])


def test_strategy_brief_and_focus_kpis_come_from_the_pack():
    content = load_content(PACK)
    view = build_baseline(content, company="Ampfield Energy", strategy="Cost Leadership", unit_labels=LABELS,
                          strategy_key="cost_leadership", team_count=2)
    assert view["strategy_key"] == "cost_leadership"
    assert "lowest-cost battery operation" in view["strategy_brief"]["summary"]
    assert view["strategy_brief"]["focus"] == ["K3_cost_kwh", "K11_yield", "K15_ap_match"]
    rows = {row["key"]: row for row in view["strategy_kpis"]}
    assert rows["K3_cost_kwh"]["value"] == "74.7 $/kWh"
    assert (rows["K11_yield"]["value"], rows["K11_yield"]["best"], rows["K11_yield"]["pct"]) == ("88.0%", "96.0%", 92)
    assert rows["K15_ap_match"]["pct"] == 72
    different = build_baseline(content, company="Ampfield Energy", strategy="Differentiation", unit_labels=LABELS,
                               strategy_key="differentiation", team_count=2)
    assert "cannot copy" in different["strategy_brief"]["summary"]
    focus = build_baseline(content, company="Ampfield Energy", strategy="Focus Strategy", unit_labels=LABELS,
                           strategy_key="focus_strategy", team_count=2)
    assert {row["key"] for row in focus["strategy_kpis"]} == {"K5_share", "K6_churn", "NPS"}
    share = next(row for row in focus["strategy_kpis"] if row["key"] == "K5_share")
    assert share["value"] == "16.7%"


def test_industry_board_starts_level_then_uses_latest_records():
    content = load_content(PACK)
    teams = [
        {"team_id": 5, "name": "Ampfield Energy", "strategy": "Cost Leadership"},
        {"team_id": 6, "name": "Cellmark Power", "strategy": "Differentiation"},
    ]
    baseline = build_industry(content, teams=teams, current_team_id=5)
    assert baseline["company_count"] == 4
    assert [row["name"] for row in baseline["incumbents"]] == content["display"]["incumbents"]
    teams_only = baseline["companies"]
    assert all(row["share_text"] == "16.7%" for row in teams_only)
    assert all(row["firm_score_text"] is None and row["rank"] is None for row in teams_only)
    assert all(row["revenue_text"] == "$15,000,000" for row in teams_only)
    assert all(row["status"] == "Baseline" for row in teams_only)
    assert all(row["share_text"] == "33.3%" for row in baseline["incumbents"])
    total = sum(row["share"] for row in teams_only) + sum(row["share"] for row in baseline["incumbents"])
    assert total == pytest.approx(1.0)

    records = {
        5: {"K5_share": 0.25, "firm_score": 0.75, "revenue": 18.0},
        6: {"K5_share": 0.15, "firm_score": 0.50, "revenue": 12.0},
    }
    played = build_industry(content, teams=teams, current_team_id=5, records=records)
    first, second = played["companies"]
    assert (first["name"], first["rank"], first["firm_score_text"]) == ("Ampfield Energy", 1, "75.0%")
    assert (second["name"], second["rank"], second["firm_score_text"]) == ("Cellmark Power", 2, "50.0%")
    assert first["is_you"] and not second["is_you"]
    assert first["share_text"] == "25.0%" and second["share_text"] == "15.0%"
    assert first["revenue_text"] == "$18,000,000"
    assert all(row["share_text"] == "30.0%" for row in played["incumbents"])
    assert played["closed_round"] is True
