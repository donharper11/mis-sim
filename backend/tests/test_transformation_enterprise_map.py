"""Enterprise map: live estate, plan dependencies, real quantities and blockers."""
from __future__ import annotations

from pathlib import Path

from app.transformation.model import load_content, new_team
from app.transformation.present import build_student_view

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "backend" / "packs" / "quellis_transformation"


def _view(commands=None):
    content = load_content(PACK)
    labels = {unit: unit.replace("_", " ").title() for unit in content["units"]}
    return build_student_view(
        content, round_number=1, revision=0, locked=False,
        commands=commands or [], team=new_team(content, "team-map"),
        history=[], unit_labels=labels,
    )


def test_map_contains_real_estate_backbone_and_blockers():
    view = _view()
    enterprise = view["map"]
    nodes = {row["id"]: row for row in enterprise["nodes"]}
    assert "external:suppliers" in nodes and "unit:operations" in nodes
    assert nodes["asset:email"]["asset_class"] == "infrastructure"
    assert nodes["asset:erp"]["asset_class"] == "application"
    assert nodes["opt:warehouse"]["asset_class"] == "infrastructure"
    assert nodes["opt:warehouse"]["status"] == "available"
    assert nodes["opt:bi_olap"]["status"] == "locked"
    assert "warehouse" in nodes["opt:bi_olap"]["blocker"].lower()
    assert nodes["decision:hub"]["kind"] == "decision"
    assert enterprise["meta"]["entity_count"] == 6
    assert enterprise["meta"]["kpi_measures"] == 23
    assert enterprise["meta"]["material_volume_text"].endswith("MWh / round")


def test_material_flow_uses_model_mwh_quantities():
    edges = [row for row in _view()["map"]["edges"] if row["lens"] == "material"]
    assert [(row["from"], row["to"]) for row in edges] == [
        ("external:suppliers", "unit:inbound_logistics"),
        ("unit:inbound_logistics", "unit:operations"),
        ("unit:operations", "unit:outbound_logistics"),
        ("unit:outbound_logistics", "external:customers"),
    ]
    assert all(row["state"] == "active" and "MWh / round" in row["volume_label"] for row in edges)


def test_locked_analytics_have_blocked_dependency_and_decision_edges():
    enterprise = _view()["map"]
    edges = enterprise["edges"]
    bi_dependency = next(row for row in edges if row["from"] == "opt:warehouse" and row["to"] == "opt:bi_olap")
    assert bi_dependency["state"] == "blocked"
    bi_decision = next(row for row in edges if row["from"] == "opt:bi_olap" and row["to"] == "decision:hub")
    assert bi_decision["state"] == "blocked"
    assert "KPI measures" in bi_decision["volume_label"]


def test_planned_buy_appears_as_planned_node_with_drawer_context():
    commands = [{
        "key": "buy_netsuite", "op": "model_buy", "option": "netsuite",
        "rollout": "basic", "train": 0.8, "licences": 1.0, "cutover": "bigbang",
    }]
    enterprise = _view(commands)["map"]
    netsuite = next(row for row in enterprise["nodes"] if row["id"] == "opt:netsuite")
    assert netsuite["status"] == "planned"
    assert netsuite["cluster"] == "operations"
    assert netsuite["action"]["route"] == "/applications"
    assert netsuite["capex_text"] == "$1,200,000"
    assert "operating cost" in netsuite["opex_text"]
    assert netsuite["feeds"] or netsuite["depends_on"]
    inherited = next(row for row in enterprise["nodes"] if row["id"] == "asset:erp")
    assert inherited["action"]["route"] == "/applications"
