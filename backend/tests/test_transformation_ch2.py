"""Pack 0.8.0 C16-4: Chapter 2 TPS/MIS/DSS/ESS/KMS roles and Power BI/Tableau."""

from __future__ import annotations

import copy
import math
import re
import sys
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).parent))
from test_quellis_pack import _engine as _base_engine  # noqa: E402

from app.simulation.content import load_runtime_pack  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import CommandV1, SheetPatchV1, SimulationError  # noqa: E402
from app.transformation import ch2  # noqa: E402
from app.transformation.model import (  # noqa: E402
    _check_ch2,
    apply_decisions,
    check_content,
    dq_factor,
    effective_use,
    kpis,
    load_content,
    new_section,
    new_team,
    run_round,
    run_scripts,
)
from app.transformation.models import TransformationRoundV1  # noqa: E402
from app.transformation.present import build_student_view  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PACK_070 = ROOT / "backend" / "packs" / "quellis_transformation"
PACK_080 = ROOT / "backend" / "packs" / "quellis_transformation_080"
ROLE_KEYS = ["tps", "mis", "dss", "ess", "kms"]


def _content():
    return load_content(PACK_080)


def _labels(content):
    return {unit: unit.replace("_", " ").title() for unit in content["units"]}


def _view(content, team, commands=None, history=None, round_number=1):
    return build_student_view(
        content, round_number=round_number, revision=0, locked=False,
        commands=commands or [], team=team, history=history or [], unit_labels=_labels(content),
    )


def _buy(option, **extra):
    command = {"key": f"buy_{option}", "op": "model_buy", "option": option, "rollout": "basic",
               "train": 1.0, "licences": 1.0, "cutover": "bigbang"}
    command.update(extra)
    return command


def _make_live(team, key, *, addons=None, sponsor=0, licences=1.0, go_live=1):
    team.golive[key] = go_live
    team.buy[key] = {
        "buy": key, "rollout": "basic", "train": 1.0, "licences": licences, "cutover": "bigbang",
        "addons": dict(addons or {}), "rollout_sponsor": int(sponsor),
    }


def _close(a, b, where):
    if isinstance(a, float) or isinstance(b, float):
        assert math.isclose(a, b, rel_tol=1e-11, abs_tol=1e-11), (where, a, b)
    else:
        assert a == b, (where, a, b)


def test_pack_080_ch2_schema_and_070_is_untouched():
    old, new = load_content(PACK_070), _content()
    assert "system_types" not in old
    assert all("system_roles" not in row for row in old["options"].values())
    assert "power_bi" not in old["options"] and "tableau" not in old["options"]
    assert "visual_analytics" not in old["data"]["cap_entity"]
    assert len(old["options"]) == 28
    assert set(new["options"]) - set(old["options"]) == {
        "process_automation_kit", "quality_control_tower", "innovation_lab", "servitization_platform",
        "supplier_exchange", "customer_value_platform", "decision_modeler", "executive_cockpit",
        "nosql_store", "hadoop_platform", "data_mining_workbench", "power_bi", "tableau", "edge_kit",
    }
    block = new["system_types"]
    assert set(block["roles"]) == set(ROLE_KEYS)
    assert [block["roles"][key]["label"] for key in ROLE_KEYS] == ["TPS", "MIS", "DSS", "ESS", "KMS"]
    assert all("system_roles" in row for row in new["options"].values())
    assert all(set(row["system_roles"]) <= set(ROLE_KEYS) for row in new["options"].values())
    assert new["options"]["sap"]["system_roles"] == ["tps", "mis"]
    assert new["options"]["power_bi"]["system_roles"] == ["mis"]
    assert new["options"]["decision_modeler"]["system_roles"] == ["dss", "mis"]
    assert new["options"]["executive_cockpit"]["system_roles"] == ["ess", "mis"]
    assert new["options"]["collab"]["system_roles"] == ["kms"]
    for key, name, capex, opex, visual, reporting in (
        ("power_bi", "Microsoft Power BI", 0.14, 0.018, 0.85, 0.45),
        ("tableau", "Tableau", 0.24, 0.032, 0.90, 0.40),
    ):
        row = new["options"][key]
        assert row["name"] == name
        assert row["asset_class"] == "application"
        assert row["need"] == 7
        assert row["lead"] == 1
        assert row["capex"] == capex and row["opex"] == opex
        assert row["caps"] == {"visual_analytics": visual, "reporting_olap": reporting}
        assert set(row["units"]) == {"finance", "sales_marketing", "technology"}
        assert "objective_gate" not in row
    assert "bi_olap" in new["options"]
    assert new["data"]["cap_entity"]["visual_analytics"] == ["ALL"]
    wired = {ref for rule in new["kpis"]["rules"].values() for ref in rule["weights"] if not ref.startswith("@")}
    assert "visual_analytics" in wired
    for kpi in ("forecast_q", "K12_inv_acc"):
        assert new["kpis"]["rules"][kpi]["weights"]["visual_analytics"] > 0
    check_content(new)
    broken = copy.deepcopy(new)
    broken["options"]["power_bi"].pop("system_roles")
    with pytest.raises(ValueError, match="system_roles"):
        check_content(broken)
    broken = copy.deepcopy(new)
    broken["system_types"]["dss"]["prerequisites"].pop()
    with pytest.raises(ValueError, match="prerequisites missing"):
        _check_ch2(broken)
    broken = copy.deepcopy(new)
    broken["system_types"]["roles"].pop("kms")
    with pytest.raises(ValueError, match="system_types.roles"):
        check_content(broken)
    broken = copy.deepcopy(new)
    broken["options"]["power_bi"]["caps"].pop("visual_analytics")
    broken["options"]["tableau"]["caps"].pop("visual_analytics")
    with pytest.raises(ValueError, match="visual_analytics"):
        _check_ch2(broken)


def test_neutral_080_reproduces_070_and_derives_no_dss_or_ess_in_baseline_scripts():
    old, new = load_content(PACK_070), _content()
    names = ["competent", "median", "negligent"]
    a, b = run_scripts(old, names).teams, run_scripts(new, names).teams
    for left, right in zip(a, b):
        for key in ("rev", "gm", "op", "spend", "budget_left", "inv", "fill", "churn_prev", "last_demand", "last_order"):
            _close(getattr(left, key), getattr(right, key), f"{left.name} {key}")
        assert left.rows == right.rows
        assert left.spend_lines == right.spend_lines
        assert "visual_analytics" not in right.E
        for t, (lk, rk) in enumerate(zip(left.kpi_hist, right.kpi_hist), 1):
            for key, value in lk.items():
                if key == "why":
                    continue
                _close(value, rk[key], f"{left.name} R{t} {key}")
            state = rk["system_types"]
            assert state["dss_enabled"] is False
            assert state["ess_enabled"] is False
            assert state["derived_caps"] == {}
    assert round(b[0].kpi_hist[-1]["firm_score"] * 100, 1) == 81.7
    assert round(b[1].kpi_hist[-1]["firm_score"] * 100, 1) == 49.6
    assert round(b[2].kpi_hist[-1]["firm_score"] * 100, 1) == 24.8
    assert round(b[0].kpi_hist[-1]["firm_score"], 4) == 0.8173
    assert round(b[1].kpi_hist[-1]["firm_score"], 4) == 0.4958
    assert round(b[2].kpi_hist[-1]["firm_score"], 4) == 0.2483


def test_power_bi_and_tableau_are_real_available_products_with_visual_analytics_effects():
    content = _content()
    for key, cap in (("power_bi", 0.85), ("tableau", 0.90)):
        command = CommandV1.model_validate(_buy(key))
        decisions = [{"buy": key, "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"}]
        team = new_team(content, key)
        apply_decisions(content, team, 1, decisions)
        assert team.golive[key] == 2
        assert team.buy[key]["option" if "option" in team.buy[key] else "buy"] == key
        assert content["options"][key]["caps"]["visual_analytics"] == cap
        assert command.option == key
    # Visual analytics is wired to forecast/inventory accuracy and is data-quality dependent.
    plain = new_team(content, "plain")
    with_bi = new_team(content, "with_bi")
    _make_live(with_bi, "power_bi")
    E_plain, _ = effective_use(content, plain, 1)
    E_bi, _ = effective_use(content, with_bi, 1)
    assert E_bi["visual_analytics"] > 0 and "visual_analytics" not in E_plain
    assert E_bi["reporting_olap"] > 0
    k_plain = kpis(content, plain, 1, E_plain, 0.45)
    k_bi = kpis(content, with_bi, 1, E_bi, 0.45)
    assert k_bi["forecast_q"] > k_plain["forecast_q"]
    assert k_bi["K12_inv_acc"] > k_plain["K12_inv_acc"]
    with_bi.err = {entity: 0.20 for entity in with_bi.err}
    assert dq_factor(content, with_bi, "visual_analytics") < 1.0
    with_bi.err = {entity: 0.02 for entity in with_bi.err}
    assert dq_factor(content, with_bi, "visual_analytics") == pytest.approx(0.96)


def test_dss_derivation_requires_data_integration_analytics_and_ai_decision_feature():
    content = _content()
    bare = new_team(content, "bare")
    initial = ch2.role_state(content, bare, 1, {})
    assert {row["key"]: row["status_text"] for row in initial["roles"]} == {
        "tps": "Not active", "mis": "Not active", "dss": "Locked", "ess": "Locked", "kms": "Not active",
    }
    dss = next(row for row in initial["roles"] if row["key"] == "dss")
    assert len(dss["prerequisites"]) == 4 and all(not row["passed"] for row in dss["prerequisites"])
    assert dss["prerequisites"][0]["actual_text"] == "none live"

    # Data + integration + BI alone do not make DSS without an AI decision feature.
    team = new_team(content, "t")
    for key in ("warehouse", "integration", "bi_olap"):
        _make_live(team, key)
    E, _ = effective_use(content, team, 1)
    no_ai = ch2.role_state(content, team, 1, E)
    assert no_ai["dss_enabled"] is False
    assert "DSS-enabled" not in ch2.option_role_tags(content, "bi_olap", no_ai)

    # Analytics & AI add-on at the threshold enables the "drop AI in" DSS mechanic.
    team.buy["bi_olap"]["addons"] = {"analytics": 60}
    E_addon, _ = effective_use(content, team, 1)
    with_addon = ch2.role_state(content, team, 1, E_addon)
    assert with_addon["dss_enabled"] is True
    assert with_addon["derived_caps"]["dss_decision_support"] == pytest.approx(0.35)
    assert E_addon["dss_decision_support"] == pytest.approx(0.35)
    assert "DSS-enabled" in ch2.option_role_tags(content, "bi_olap", with_addon)
    # Add-on below 50 does not enable DSS.
    team.buy["bi_olap"]["addons"] = {"analytics": 40}
    E_low, _ = effective_use(content, team, 1)
    assert ch2.role_state(content, team, 1, E_low)["dss_enabled"] is False

    # Authored decision features (data mining / decision modelling) enable DSS without the add-on.
    dm_team = new_team(content, "dm")
    for key in ("warehouse", "integration", "data_mining_workbench"):
        _make_live(dm_team, key)
    E_dm, _ = effective_use(content, dm_team, 1)
    dm_state = ch2.role_state(content, dm_team, 1, E_dm)
    assert dm_state["dss_enabled"] is True
    assert E_dm["dss_decision_support"] == pytest.approx(0.35)
    # A stronger authored capability keeps its higher level.
    modeler = new_team(content, "modeler")
    for key in ("warehouse", "integration", "decision_modeler"):
        _make_live(modeler, key)
    modeler.adopt["decision_modeler"] = 1.0
    E_modeler, _ = effective_use(content, modeler, 1)
    assert ch2.role_state(content, modeler, 1, E_modeler)["dss_enabled"] is True
    assert E_modeler["dss_decision_support"] > 0.35


def test_ess_derivation_requires_presentation_portal_security_and_executive_support():
    content = _content()
    team = new_team(content, "t")
    for key in ("warehouse", "integration", "bi_olap"):
        _make_live(team, key)
    team.buy["bi_olap"]["addons"] = {"analytics": 60}
    E, _ = effective_use(content, team, 1)
    state = ch2.role_state(content, team, 1, E)
    assert state["dss_enabled"] is True and state["ess_enabled"] is False
    ess = next(row for row in state["roles"] if row["key"] == "ess")
    assert len(ess["prerequisites"]) == 5
    assert [row["passed"] for row in ess["prerequisites"]] == [True, False, False, False, False]

    # Power BI gives presentation; portal, security and support still fail.
    _make_live(team, "power_bi", addons={"mobile_portal": 60})
    E2, _ = effective_use(content, team, 1)
    state2 = ch2.role_state(content, team, 1, E2)
    ess2 = next(row for row in state2["roles"] if row["key"] == "ess")
    assert state2["ess_enabled"] is False
    assert [row["passed"] for row in ess2["prerequisites"]] == [True, True, True, False, False]
    # Security add-on passes security; sponsorship still missing.
    team.buy["power_bi"]["addons"]["security"] = 60
    E3, _ = effective_use(content, team, 1)
    state3 = ch2.role_state(content, team, 1, E3)
    ess3 = next(row for row in state3["roles"] if row["key"] == "ess")
    assert state3["ess_enabled"] is False
    assert [row["passed"] for row in ess3["prerequisites"]] == [True, True, True, True, False]
    # Senior sponsorship completes ESS.
    team.buy["power_bi"]["rollout_sponsor"] = 60
    E4, _ = effective_use(content, team, 1)
    state4 = ch2.role_state(content, team, 1, E4)
    assert state4["ess_enabled"] is True
    assert state4["derived_caps"]["ess_executive"] == pytest.approx(0.30)
    assert E4["ess_executive"] == pytest.approx(0.30)
    tags = ch2.option_role_tags(content, "power_bi", state4)
    assert tags == ["MIS", "DSS-enabled", "ESS-enabled"]
    assert "ESS-enabled" in ch2.option_role_tooltip(content, "power_bi", state4)

    # The executive cockpit is an authored executive module: it supplies presentation, portal and support.
    cockpit = new_team(content, "cockpit")
    for key in ("bi_olap", "executive_cockpit"):
        _make_live(cockpit, key)
    cockpit.buy["executive_cockpit"]["addons"] = {"security": 60}
    E_cockpit, _ = effective_use(content, cockpit, 1)
    state_cockpit = ch2.role_state(content, cockpit, 1, E_cockpit)
    assert state_cockpit["dss_enabled"] is False and state_cockpit["ess_enabled"] is True
    assert E_cockpit["ess_executive"] == pytest.approx(0.30)


def test_derived_dss_and_ess_affect_kpis_and_round_records_without_flat_bonus():
    content = _content()
    section = new_section(content, ["dss", "ess", "plain"])
    dss_team, ess_team, plain = section.teams
    for team in (dss_team, ess_team, plain):
        _make_live(team, "warehouse")
        _make_live(team, "integration")
        _make_live(team, "bi_olap")
    dss_team.buy["bi_olap"]["addons"] = {"analytics": 60}
    ess_team.buy["bi_olap"]["addons"] = {"analytics": 60}
    _make_live(ess_team, "power_bi", addons={"mobile_portal": 60, "security": 60}, sponsor=60)
    records = run_round(section, 1, [[], [], []])
    r_dss, r_ess, r_plain = records
    assert r_dss["system_types"]["dss_enabled"] is True
    assert r_dss["system_types"]["ess_enabled"] is False
    assert r_ess["system_types"]["dss_enabled"] is True
    assert r_ess["system_types"]["ess_enabled"] is True
    assert r_plain["system_types"]["dss_enabled"] is False
    assert r_dss["forecast_q"] > r_plain["forecast_q"]
    assert r_dss["K12_inv_acc"] > r_plain["K12_inv_acc"]
    assert r_ess["forecast_q"] > r_dss["forecast_q"]
    assert r_ess["K16_close_days"] < r_dss["K16_close_days"]
    # The derived capability is attributed in the why inputs; no flat score block was added.
    dss_inputs = {row["name"]: row for row in r_dss["why"]["forecast_q"]["inputs"]}
    assert dss_inputs["dss_decision_support"]["level"] == pytest.approx(0.35)
    assert dss_inputs["ess_executive"]["level"] == pytest.approx(0.0)
    ess_inputs = {row["name"]: row for row in r_ess["why"]["forecast_q"]["inputs"]}
    assert ess_inputs["ess_executive"]["level"] == pytest.approx(0.30)
    assert "ess_executive" not in content["scoring"]["kpis"]
    assert "dss_decision_support" in content["kpis"]["rules"]["forecast_q"]["weights"]
    assert content["kpis"]["rules"]["forecast_q"]["weights"]["dss_decision_support"] == 0.15
    assert content["kpis"]["rules"]["forecast_q"]["weights"]["ess_executive"] == 0.05
    assert content["kpis"]["rules"]["K12_inv_acc"]["weights"]["dss_decision_support"] == 0.10
    assert content["kpis"]["rules"]["K16_close_days"]["weights"]["ess_executive"] == 0.08
    # TPS/MIS operational outcome wiring remains the calibrated baseline.
    old = load_content(PACK_070)
    for kpi in ("K15_ap_match", "K16_close_days", "K12_inv_acc", "K11_yield", "K18_uptime"):
        for cap, weight in old["kpis"]["rules"][kpi]["weights"].items():
            assert content["kpis"]["rules"][kpi]["weights"][cap] == weight


def test_student_view_exposes_role_chips_prerequisites_map_flows_and_history():
    content = _content()
    fresh = new_team(content, "fresh")
    opening = _view(content, fresh)
    st = opening["system_types"]
    assert [row["key"] for row in st["roles"]] == ROLE_KEYS
    assert all(not row["active"] for row in st["roles"])
    assert len(st["roles"][2]["prerequisites"]) == 4
    assert len(st["roles"][3]["prerequisites"]) == 5
    options = {row["key"]: row for row in opening["options"]}
    assert options["power_bi"]["role_tags"] == ["MIS"]
    assert options["tableau"]["role_tags"] == ["MIS"]
    assert options["sap"]["role_tags"] == ["TPS", "MIS"]
    assert options["collab"]["role_tags"] == ["KMS"]
    assert "DSS-enabled" not in options["power_bi"]["role_tags"]
    assert "DSS locked" in options["power_bi"]["role_tooltip"]
    assert "ESS locked" in options["power_bi"]["role_tooltip"]
    assert opening["map"]["diagnostics"]["system_types"]["ess_enabled"] is False

    # Configured team: derived tags, tooltips, map data -> BI edge and role statuses.
    team = new_team(content, "ready")
    for key in ("warehouse", "integration", "bi_olap", "hubspot", "collab"):
        _make_live(team, key)
    team.buy["bi_olap"]["addons"] = {"analytics": 60}
    _make_live(team, "power_bi", addons={"mobile_portal": 60, "security": 60}, sponsor=60)
    view = _view(content, team, round_number=2)
    configured = view["system_types"]
    assert {row["key"]: row["status_text"] for row in configured["roles"]} == {
        "tps": "Active", "mis": "Active", "dss": "Enabled", "ess": "Enabled", "kms": "Active",
    }
    options = {row["key"]: row for row in view["options"]}
    assert options["power_bi"]["role_tags"] == ["MIS", "DSS-enabled", "ESS-enabled"]
    assert "DSS-enabled" in options["power_bi"]["role_tooltip"]
    assert "ESS-enabled" in options["power_bi"]["role_tooltip"]
    assert options["bi_olap"]["role_tags"] == ["DSS-enabled", "MIS"] or set(options["bi_olap"]["role_tags"]) == {"MIS", "DSS-enabled"}
    assert view["map"]["diagnostics"]["system_types"]["dss_enabled"] is True
    nodes = {node["id"]: node for node in view["map"]["nodes"]}
    assert nodes["opt:power_bi"]["cluster"] == "analytics"
    edges = {(edge["from"], edge["to"], edge["label"]) for edge in view["map"]["edges"]}
    assert ("opt:warehouse", "opt:power_bi", "Cleansed data feed") in edges
    assert ("opt:power_bi", "decision:hub", "Decision input") in edges

    # A closed round stores system types in history and the debrief payload.
    section = new_section(content, ["ready"])
    played = section.teams[0]
    for key in ("warehouse", "integration", "bi_olap"):
        _make_live(played, key)
    played.buy["bi_olap"]["addons"] = {"analytics": 60}
    _make_live(played, "power_bi", addons={"mobile_portal": 60, "security": 60}, sponsor=60)
    rec = run_round(section, 1, [[]])[0]
    played_view = _view(content, section.teams[0], history=[(1, rec)], round_number=2)
    assert played_view["history"][0]["system_types"]["dss_enabled"] is True
    assert played_view["history"][0]["system_types"]["ess_enabled"] is True
    visible_parts = [configured["intro"]]
    for row in configured["roles"]:
        visible_parts.extend([row["label"], row["name"], row["description"], row["effect"], row["status_text"], row["note"]])
        for pre in row["prerequisites"]:
            visible_parts.extend([pre["label"], pre["detail"], pre["actual_text"]])
    visible = " ".join(part for part in visible_parts if isinstance(part, str))
    assert not re.search(r"\b[a-z]+_[a-z0-9_]*\b", visible)


def test_service_accepts_power_bi_purchase_and_records_system_types(tmp_path):
    pack = load_runtime_pack(PACK_080)
    engine = _base_engine(tmp_path / "ch2.db")
    TransformationRoundV1.__table__.create(engine)
    service = SimulationService(engine, pack)
    service.initialize(1, 1, "cost_leadership")

    def patch(commands):
        return SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})

    commands = [_buy("power_bi", addons={"analytics": 60})]
    view = service.patch_sheet(1, 1, 1, 0, patch(commands))
    locked = service.lock(1, 1, 1, view.revision).locked_revision
    service.advance(1, 1, 1, locked)
    with Session(engine) as session:
        row = session.get(TransformationRoundV1, (1, 1))
        state = row.state["teams"]["1"]
        record = row.results["1"]["record"]
        assert "power_bi" in state["buy"]
        assert record["system_types"]["dss_enabled"] is False
        assert record["system_types"]["ess_enabled"] is False
    engine.dispose()
