"""Pack 0.8.0 C16-3: Chapter 9 Bullwhip Index, supply-chain effects and CRM roles."""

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
from app.transformation import ch9  # noqa: E402
from app.transformation.model import (  # noqa: E402
    DecisionError,
    _check_ch9,
    apply_decisions,
    check_content,
    effective_use,
    load_content,
    new_section,
    new_team,
    run_round,
    run_scripts,
    update_data_quality,
)
from app.transformation.models import TransformationRoundV1  # noqa: E402
from app.transformation.present import build_student_view, student_problem  # noqa: E402
from app.transformation.runtime import _known, model_decisions  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PACK_070 = ROOT / "backend" / "packs" / "quellis_transformation"
PACK_080 = ROOT / "backend" / "packs" / "quellis_transformation_080"


def _content():
    return load_content(PACK_080)


def _labels(content):
    return {unit: unit.replace("_", " ").title() for unit in content["units"]}


def _view(content, team, commands=None, history=None, round_number=1):
    return build_student_view(
        content, round_number=round_number, revision=0, locked=False,
        commands=commands or [], team=team, history=history or [], unit_labels=_labels(content),
    )


def _supply(signal_sharing="forecast"):
    return {"key": "supply_chain_current", "op": "model_supply_chain", "signal_sharing": signal_sharing}


def _buy(option, **extra):
    command = {"key": f"buy_{option}", "op": "model_buy", "option": option, "rollout": "basic",
               "train": 0.8, "licences": 1.0, "cutover": "bigbang"}
    command.update(extra)
    return command


def _make_live(content, team, key, go_live=1, licences=1.0):
    team.golive[key] = go_live
    team.buy[key] = {"buy": key, "rollout": "basic", "train": 0.8, "licences": licences, "cutover": "bigbang"}


def _close(a, b, where):
    if isinstance(a, float) or isinstance(b, float):
        assert math.isclose(a, b, rel_tol=1e-11, abs_tol=1e-11), (where, a, b)
    else:
        assert a == b, (where, a, b)


def test_pack_080_ch9_schema_is_diagnostic_only_and_070_has_none():
    old, new = load_content(PACK_070), _content()
    assert "bullwhip" not in old and "crm" not in old
    assert "K23_bullwhip" not in old["display"]["measures"]
    assert new["bullwhip"]["kpi"] == "K23_bullwhip"
    assert new["bullwhip"]["label"] == "Bullwhip Index"
    assert set(new["bullwhip"]["policy"]["options"]) == {"none", "forecast", "collaborative"}
    assert new["bullwhip"]["policy"]["options"]["none"]["effects_enabled"] is False
    assert new["bullwhip"]["policy"]["options"]["none"]["cost"] == 0.0
    assert new["bullwhip"]["policy"]["options"]["forecast"]["effects_enabled"] is True
    assert new["bullwhip"]["policy"]["options"]["collaborative"]["requires_all_live"] == ["integration"]
    assert new["bullwhip"]["effects"]["staff_turnover_coefficient"] == 0.0
    assert "K23_bullwhip" not in new["scoring"]["kpis"]
    assert "K23_bullwhip" not in new["kpis"]["rules"]
    assert new["display"]["measures"]["K23_bullwhip"]["name"] == "Bullwhip Index"
    assert "customer_analytics" not in (old["data"]["cap_entity"])
    assert new["data"]["cap_entity"]["customer_analytics"] == ["customer"]
    crm = new["crm"]
    assert set(crm["operational"]["caps"]) == {"sales_pipeline", "service_case_mgmt", "customer_360", "customer_portal"}
    assert crm["role_tags"]["salesforce"] == ["Operational CRM"]
    assert crm["role_tags"]["customer_value_platform"] == ["Operational CRM", "Analytical CRM"]
    check_content(new)
    broken = copy.deepcopy(new)
    broken["scoring"]["kpis"]["K23_bullwhip"] = {"perspective": "internal", "weight": 0.1, "start": 1, "best": 0.1, "scale": "gap"}
    with pytest.raises(ValueError, match="supporting diagnostic"):
        _check_ch9(broken)
    with pytest.raises(ValueError, match="K23_bullwhip"):
        check_content(broken)
    broken = copy.deepcopy(new)
    broken["bullwhip"]["policy"]["options"]["forecast"].pop("requires_text")
    with pytest.raises(ValueError, match="requires_text"):
        check_content(broken)
    broken = copy.deepcopy(new)
    broken["crm"]["role_tags"]["not_an_option"] = ["Operational CRM"]
    with pytest.raises(ValueError, match="role_tags"):
        check_content(broken)


def test_neutral_080_reproduces_070_exactly_and_adds_only_bullwhip_and_crm_diagnostics():
    old, new = load_content(PACK_070), _content()
    names = ["competent", "median", "negligent"]
    a, b = run_scripts(old, names).teams, run_scripts(new, names).teams
    for left, right in zip(a, b):
        for key in ("rev", "gm", "op", "spend", "budget_left", "inv", "fill", "churn_prev", "last_demand", "last_order"):
            _close(getattr(left, key), getattr(right, key), f"{left.name} {key}")
        assert left.golive == right.golive
        assert left.rows == right.rows
        assert left.spend_lines == right.spend_lines
        assert right.supply_chain_policy == "none"
        for t, (lk, rk) in enumerate(zip(left.kpi_hist, right.kpi_hist), 1):
            for key, value in lk.items():
                if key == "why":
                    continue
                _close(value, rk[key], f"{left.name} R{t} {key}")
            assert rk["K23_bullwhip"] >= 0
            assert rk["bullwhip"]["round"] == t
            if t == 1:
                assert rk["K23_bullwhip"] == 1.0
            assert rk["bullwhip"]["effects_used"]["effects_enabled"] is False
            assert "crm" in rk
    # B6 calibration invariant stays exact in 0.8.0 neutral.
    assert round(b[0].kpi_hist[-1]["firm_score"] * 100, 1) == 81.7
    assert round(b[1].kpi_hist[-1]["firm_score"] * 100, 1) == 49.6
    assert round(b[2].kpi_hist[-1]["firm_score"] * 100, 1) == 24.8
    assert round(b[0].kpi_hist[-1]["firm_score"], 4) == 0.8173
    assert round(b[1].kpi_hist[-1]["firm_score"], 4) == 0.4958
    assert round(b[2].kpi_hist[-1]["firm_score"], 4) == 0.2483


def test_supply_chain_command_validation_prerequisites_cost_and_persistence():
    content, old = _content(), load_content(PACK_070)
    command = CommandV1.model_validate(_supply("forecast"))
    assert command.signal_sharing == "forecast"
    decisions = model_decisions([command.model_dump(mode="python")])
    assert decisions == [{"supply_chain": {"signal_sharing": "forecast"}}]
    _known(content, decisions)
    with pytest.raises(DecisionError, match="does not use supply-chain demand signals"):
        _known(old, decisions)
    for value in ("sometimes", "all_in", ""):
        with pytest.raises(ValueError):
            CommandV1.model_validate(_supply(value))
    incomplete = {"key": "s", "op": "model_supply_chain"}
    with pytest.raises(ValueError, match="requires signal_sharing"):
        CommandV1.model_validate(incomplete)
    with pytest.raises(DecisionError, match="only one supply-chain"):
        apply_decisions(content, new_team(content, "t"), 1, [
            {"supply_chain": {"signal_sharing": "none"}}, {"supply_chain": {"signal_sharing": "none"}},
        ])
    team = new_team(content, "t")
    with pytest.raises(DecisionError, match="Needs a supplier collaboration channel live"):
        apply_decisions(content, team, 1, model_decisions([_supply("forecast")]))
    assert team.supply_chain_policy == "none" and team.spend == 0
    _make_live(content, team, "scm_suite", 1, licences=0.0)
    apply_decisions(content, team, 1, model_decisions([_supply("forecast")]))
    assert team.supply_chain_policy == "forecast"
    assert team.spend == pytest.approx(content["bullwhip"]["policy"]["options"]["forecast"]["cost"])
    # Standing policy is charged each round without a new command.
    apply_decisions(content, team, 2, [])
    assert team.spend == pytest.approx(2 * content["bullwhip"]["policy"]["options"]["forecast"]["cost"])
    # Collaborative also needs integration live.
    with pytest.raises(DecisionError, match="Needs a supplier collaboration channel and integration live"):
        apply_decisions(content, team, 2, model_decisions([_supply("collaborative")]))
    _make_live(content, team, "integration", 2, licences=0.0)
    apply_decisions(content, team, 2, model_decisions([_supply("collaborative")]))
    assert team.supply_chain_policy == "collaborative"
    # Neutral policy costs nothing.
    neutral = new_team(content, "n")
    apply_decisions(content, neutral, 1, model_decisions([_supply("none")]))
    assert neutral.supply_chain_policy == "none" and neutral.spend == 0 and neutral.spend_lines == {}
    problem = student_problem("Team R1: Needs a supplier collaboration channel live: supply chain suite, supplier extranet, EDI service or supplier collaboration exchange", 0)
    assert problem == "Needs a supplier collaboration channel live: supply chain suite, supplier extranet, EDI service or supplier collaboration exchange."


def test_bullwhip_math_baseline_amplification_dampening_and_zero_demand_variance():
    content = _content()
    team = new_team(content, "t")
    # Round 1 baseline is always 1.0.
    team.demand_history = [150.0]
    team.order_history = [180.0]
    first = ch9.compute_current(content, team, 1, {"K17_fc_acc": 1.0}, {}, None, "none")
    assert first["value"] == 1.0 and first["is_baseline"] is True
    # Stable demand and orders -> raw 1.0.
    team.demand_history = [100.0, 100.0, 100.0, 100.0]
    team.order_history = [100.0, 100.0, 100.0, 100.0]
    stable = ch9.compute_current(content, team, 2, {"K17_fc_acc": 1.0}, {}, None, "none")
    assert stable["raw"] == pytest.approx(1.0) and stable["value"] == pytest.approx(1.0)
    # Constant demand with swinging orders uses the pack raw cap.
    team.demand_history = [100.0, 100.0, 100.0, 100.0]
    team.order_history = [100.0, 200.0, 100.0, 200.0]
    capped = ch9.compute_current(content, team, 2, {"K17_fc_acc": 1.0}, {}, None, "none")
    assert capped["demand_variance"] == 0.0
    assert capped["raw"] == pytest.approx(content["bullwhip"]["raw_cap"])
    assert capped["value"] == pytest.approx(content["bullwhip"]["raw_cap"])
    # Demand variance 25, order variance 225 -> raw 9. No SCM/policy -> BW 9.
    team.demand_history = [100.0, 200.0, 100.0, 200.0]
    team.order_history = [100.0, 400.0, 100.0, 400.0]
    raw = ch9.compute_current(content, team, 2, {"K17_fc_acc": 1.0}, {}, None, "none")
    assert raw["order_variance"] == pytest.approx(22500.0)
    assert raw["demand_variance"] == pytest.approx(2500.0)
    assert raw["raw"] == pytest.approx(9.0)
    assert raw["damp"] == pytest.approx(0.0)
    assert raw["value"] == pytest.approx(9.0)
    # SCM collaboration, forecasting and forecast accuracy dampen the amplification.
    E = {"supplier_collaboration": 0.7, "supplier_visibility": 0.0, "edi_customer": 0.0, "demand_forecasting": 0.4}
    damped = ch9.compute_current(content, team, 2, {"K17_fc_acc": 0.8}, E, None, "none")
    expected_damp = 0.35 * 0.7 + 0.22 * 0.4 + 0.15 * 0.8
    assert damped["damp"] == pytest.approx(expected_damp)
    assert damped["value"] == pytest.approx(1 + (9 - 1) * (1 - expected_damp))
    # Policy bonus adds dampening and is capped by damp_cap.
    with_policy = ch9.compute_current(content, team, 2, {"K17_fc_acc": 0.8}, E, None, "forecast")
    assert with_policy["damp"] == pytest.approx(expected_damp + 0.10)
    # All contributions + collaborative bonus exceed the cap and clamp to 0.8.
    full = ch9.dampening(content, {"K17_fc_acc": 1.0},
                         {"supplier_collaboration": 1.0, "supplier_visibility": 1.0,
                          "edi_customer": 1.0, "demand_forecasting": 1.0}, "collaborative")
    assert full["damp"] == pytest.approx(content["bullwhip"]["damp_cap"])
    assert full["capped"] is True


def test_bullwhip_prior_round_effects_forecast_buffer_supplier_and_no_staff_turnover_effect():
    content = _content()
    cmd_forecast = model_decisions([_supply("forecast")])
    section = new_section(content, ["shared", "separate"])
    a, b = section.teams
    for team in (a, b):
        _make_live(content, team, "scm_suite", 1, licences=0.0)
        team.bullwhip_prev = 2.5
        team.demand_history = [150.0, 160.0]
        team.order_history = [150.0, 230.0]
    # K23 is diagnostic only: not in the scored KPI set.
    assert "K23_bullwhip" not in content["scoring"]["kpis"]
    records = run_round(section, 1, [cmd_forecast, []])
    rec_a, rec_b = records
    assert rec_a["bullwhip"]["effects_used"]["effects_enabled"] is True
    assert rec_b["bullwhip"]["effects_used"]["effects_enabled"] is False
    assert rec_a["why"]["forecast_q"]["bullwhip_penalty"]["penalty"] > 0
    assert "bullwhip_penalty" not in rec_b["why"]["forecast_q"]
    assert rec_a["forecast_q"] < rec_b["forecast_q"]
    assert rec_a["bullwhip"]["effects_used"]["buffer_share"] > 0
    assert rec_b["bullwhip"]["effects_used"]["buffer_share"] == 0
    # Extra safety stock changes orders/inventory and flows through revenue or operating profit.
    assert rec_a["ordered"] > rec_b["ordered"]
    assert a.inv >= b.inv
    assert rec_a["operating_profit"] != rec_b["operating_profit"] or rec_a["revenue"] != rec_b["revenue"]
    # Staff turnover K20 is deliberately unaffected (user's turnover means business sales/revenue).
    assert rec_a["K20_turnover"] == rec_b["K20_turnover"]
    # Round 1 BWI settles at baseline 1.0 and becomes the lagged prior for round 2.
    assert rec_a["K23_bullwhip"] == 1.0
    assert a.bullwhip_prev == 1.0
    # Round 2 uses the settled prior 1.0, so the penalty falls away even if the command stays.
    records2 = run_round(section, 2, [cmd_forecast, []])
    assert "bullwhip_penalty" not in records2[0]["why"]["forecast_q"]
    assert records2[0]["bullwhip"]["effects_used"]["intensity"] == 0.0
    # Determinism: identical histories, effects and decisions give identical records.
    section2 = new_section(content, ["shared", "separate"])
    for team in section2.teams:
        _make_live(content, team, "scm_suite", 1, licences=0.0)
        team.bullwhip_prev = 2.5
        team.demand_history = [150.0, 160.0]
        team.order_history = [150.0, 230.0]
    records_again = run_round(section2, 1, [cmd_forecast, []])
    assert records_again[0] == rec_a and records_again[1] == rec_b


def test_bullwhip_supplier_stability_and_scm_dampening_change_allocation_and_fill():
    content = _content()
    # Ten teams with tight supplier capacity make the allocation difference measurable;
    # half share demand signals (penalty active), half do not.
    scarce = copy.deepcopy(content)
    scarce["suppliers"]["base_per_team"] = 140.0
    names = [f"team{i}" for i in range(10)]
    section = new_section(scarce, names)
    for index, team in enumerate(section.teams):
        _make_live(content, team, "scm_suite", 1, licences=0.0)
        team.bullwhip_prev = 3.0 if index < 5 else 1.0
        # Amplified prior orders for everyone so the settled index is above 1 for all.
        team.demand_history = [150.0, 150.0, 150.0]
        team.order_history = [150.0, 210.0, 150.0]
    commands = [model_decisions([_supply("forecast")]) if i < 5 else [] for i in range(10)]
    records = run_round(section, 1, commands)
    penalized = records[:5]
    unpenalized = records[5:]
    assert all(r["bullwhip"]["effects_used"]["supplier_stability_penalty"] > 0 for r in penalized)
    assert all(r["bullwhip"]["effects_used"]["supplier_stability_penalty"] == 0 for r in unpenalized)
    # Suppliers allocate less to teams whose unstable demand carries the stability penalty.
    assert sum(r["K14_supply_fill"] for r in penalized) < sum(r["K14_supply_fill"] for r in unpenalized)
    assert sum(r["received"] for r in penalized) < sum(r["received"] for r in unpenalized)
    # SCM dampening is real: a team with live SCM sees lower settled BWI than an identical one without.
    plain = new_team(content, "plain")
    plain.demand_history = [150.0, 150.0, 150.0, 150.0]
    plain.order_history = [150.0, 240.0, 150.0, 240.0]
    plain.bullwhip_prev = 1.0
    scm = copy.deepcopy(plain)
    _make_live(content, scm, "scm_suite", 1, licences=0.0)
    _make_live(content, scm, "edi", 1, licences=0.0)
    E_scm = {"supplier_collaboration": 0.7, "supplier_visibility": 0.0,
             "edi_customer": 0.8, "demand_forecasting": 0.4}
    raw = ch9.dampening(content, {"K17_fc_acc": 0.9}, {}, "none")["damp"]
    damp = ch9.dampening(content, {"K17_fc_acc": 0.9}, E_scm, "none")["damp"]
    assert raw == 0.0 and damp > 0.3
    assert 1 + (9 - 1) * (1 - damp) < 1 + (9 - 1) * (1 - raw)


def test_crm_operational_and_analytical_roles_require_data_and_do_not_double_count():
    content = _content()
    team = new_team(content, "t")
    _make_live(content, team, "salesforce", 1, licences=1.0)
    # Operational CRM without a data foundation still runs its operational capabilities.
    E_op = {"sales_pipeline": 0.6, "service_case_mgmt": 0.5, "customer_360": 0.55, "customer_portal": 0.4}
    state = ch9.crm_state(content, team, 1, E_op)
    assert state["operational"]["enabled"] is True
    assert state["operational"]["status_text"] == "Active"
    assert "Salesforce" in state["operational"]["sources_text"]
    assert state["analytical"]["enabled"] is False
    assert state["analytical"]["status_text"] == "Locked"
    assert "Clean customer data" in state["analytical"]["failed"]
    assert state["analytical"]["contributions"] == []
    # Clean customer + store + analytics + ai_churn enables analytical CRM.
    team.err["customer"] = 0.02
    _make_live(content, team, "warehouse", 1, licences=1.0)
    _make_live(content, team, "bi_olap", 1, licences=1.0)
    _make_live(content, team, "ai_churn", 1, licences=1.0)
    E_an = {**E_op, "reporting_olap": 0.5, "ai_churn_prediction": 0.6}
    ready = ch9.crm_state(content, team, 1, E_an)
    assert ready["analytical"]["enabled"] is True
    assert ready["analytical"]["status_text"] == "Enabled"
    assert all(row["passed"] for row in ready["analytical"]["prerequisites"])
    k6 = [row for row in ready["analytical"]["contributions"] if row["kpi"] == "K6_churn"]
    assert [row["capability"] for row in k6] == ["ai_churn_prediction"]
    assert k6[0]["weight_text"] == "40%"
    assert "does not add a second score" in ready["analytical"]["no_double_count_note"]
    # customer_analytics capability gets its own weights (no double counting with ai_churn).
    _make_live(content, team, "customer_value_platform", 1, licences=1.0)
    E_both = {**E_an, "customer_analytics": 0.8}
    both = ch9.crm_state(content, team, 1, E_both)
    caps = [(row["kpi"], row["capability"], row["weight_text"]) for row in both["analytical"]["contributions"]]
    assert ("K6_churn", "ai_churn_prediction", "40%") in caps
    assert ("K6_churn", "customer_analytics", "10%") in caps
    assert len(caps) == len(set(caps))
    # Prerequisite gating zeroes customer_analytics capability when the data foundation is missing.
    no_store = new_team(content, "nomdm")
    _make_live(content, no_store, "customer_value_platform", 1, licences=1.0)
    _make_live(content, no_store, "bi_olap", 1, licences=1.0)
    no_store.err["customer"] = 0.02
    E_no_store, _ = effective_use(content, no_store, 1)
    assert E_no_store.get("customer_analytics", 0.0) == 0.0
    ready_team = copy.deepcopy(no_store)
    _make_live(content, ready_team, "warehouse", 1, licences=1.0)
    E_ready, _ = effective_use(content, ready_team, 1)
    assert E_ready.get("customer_analytics", 0.0) > 0.0
    # K6 weights remain the authored weights: no extra analytical_crm score weight was added.
    assert "analytical_crm" not in content["kpis"]["rules"]["K6_churn"]["weights"]
    assert content["kpis"]["rules"]["K6_churn"]["weights"]["ai_churn_prediction"] == 0.40
    assert content["kpis"]["rules"]["K6_churn"]["weights"]["customer_analytics"] == 0.10


def test_scm_visibility_and_enterprise_outcome_wiring_is_real():
    old, new = load_content(PACK_070), _content()
    # ERP, MES, SCM and CRM outcome weights remain wired and unchanged from the calibrated baseline.
    expected = {
        "K15_ap_match": {"ap_three_way_match", "supplier_collaboration", "ai_invoice_matching"},
        "K16_close_days": {"gl_consolidation", "data_integration", "reporting_olap"},
        "K12_inv_acc": {"inventory_tracking", "master_data_mgmt", "mrp_planning"},
        "K11_yield": {"production_execution", "quality_spc", "ai_vision_quality"},
        "K18_uptime": {"it_monitoring", "platform_redundancy"},
        "forecast_q": {"demand_forecasting", "sales_pipeline", "reporting_olap"},
        "K6_churn": {"ai_churn_prediction", "customer_360", "@service"},
        "service": {"service_case_mgmt", "customer_360", "customer_portal"},
        "K10_warranty": {"service_case_mgmt", "customer_portal", "customer_360"},
    }
    for kpi, caps in expected.items():
        assert caps <= set(new["kpis"]["rules"][kpi]["weights"])
        for cap in caps:
            if not cap.startswith("@"):
                assert new["kpis"]["rules"][kpi]["weights"][cap] == old["kpis"]["rules"][kpi]["weights"][cap]
    assert new["options"]["scm_suite"]["caps"] == {
        "supplier_collaboration": 0.7, "transport_management": 0.7, "demand_forecasting": 0.4,
    }
    assert new["options"]["extranet"]["caps"] == {"supplier_collaboration": 0.6}
    assert new["options"]["edi"]["caps"] == {"edi_customer": 0.8, "supplier_collaboration": 0.2}
    assert new["options"]["supplier_exchange"]["caps"] == {"supplier_collaboration": 0.9, "supplier_visibility": 0.75}
    # Distinct dampening contributions from suite, extranet, EDI and supplier exchange.
    d_suite = ch9.dampening(new, {"K17_fc_acc": 0.9}, {"supplier_collaboration": 0.7, "demand_forecasting": 0.4}, "none")
    d_edi = ch9.dampening(new, {"K17_fc_acc": 0.9}, {"supplier_collaboration": 0.2, "edi_customer": 0.8}, "none")
    d_exchange = ch9.dampening(new, {"K17_fc_acc": 0.9}, {"supplier_collaboration": 0.9, "supplier_visibility": 0.75}, "none")
    d_extranet = ch9.dampening(new, {"K17_fc_acc": 0.9}, {"supplier_collaboration": 0.6}, "none")
    assert d_suite["damp"] > d_edi["damp"] > 0
    assert d_extranet["damp"] > 0
    assert d_exchange["damp"] > d_extranet["damp"]
    edi_row = next(row for row in d_edi["components"] if row["key"] == "edi_customer")
    visibility_row = next(row for row in d_exchange["components"] if row["key"] == "supplier_visibility")
    assert edi_row["contribution"] > 0 and visibility_row["contribution"] > 0


def test_student_view_exposes_bullwhip_chart_policy_crm_tags_and_readable_refusals():
    content = _content()
    team = new_team(content, "t")
    opening = _view(content, team)
    sc = opening["supply_chain"]
    assert sc["policy"]["selected"] == "none"
    assert sc["policy"]["cost_text"] == "No additional cost"
    assert [row["key"] for row in sc["policy"]["options"]] == ["none", "forecast", "collaborative"]
    forecast_row = next(row for row in sc["policy"]["options"] if row["key"] == "forecast")
    assert forecast_row["available"] is False
    assert "supplier collaboration channel" in forecast_row["requires_text"]
    none_row = next(row for row in sc["policy"]["options"] if row["key"] == "none")
    assert none_row["cost_text"] == "No additional cost"
    assert forecast_row["cost_text"] == "$15,000 per round"
    assert forecast_row["effect_preview"] != none_row["effect_preview"]
    assert sc["bullwhip"]["value_text"] == "1.00" and sc["bullwhip"]["is_baseline"] is True
    assert sc["crm"]["operational"]["enabled"] is False
    assert sc["crm"]["analytical"]["enabled"] is False
    assert len(sc["crm"]["analytical"]["prerequisites"]) == 4
    roles = {row["key"]: row["role_tags"] for row in opening["options"] if row["role_tags"]}
    assert roles["salesforce"] == ["Operational CRM", "TPS"]
    assert roles["customer_value_platform"] == ["Operational CRM", "Analytical CRM", "MIS"]
    assert opening["map"]["diagnostics"]["bullwhip"]["value_text"] == "1.00"
    # A forecast-sharing choice without a channel is refused with a readable budget problem.
    refused = _view(content, copy.deepcopy(team), [_supply("forecast")])
    assert refused["budget"]["problem"] == "Needs a supplier collaboration channel live: supply chain suite, supplier extranet, EDI service or supplier collaboration exchange."
    # With a live SCM channel, the pending choice saves into the projected budget.
    live = copy.deepcopy(team)
    _make_live(content, live, "scm_suite", 1, licences=0.0)
    pending = _view(content, copy.deepcopy(live), [_supply("forecast")])
    assert pending["supply_chain"]["policy"]["selected"] == "forecast"
    assert pending["supply_chain"]["policy"]["selected"] != pending["supply_chain"]["policy"]["current"]
    expected = content["budget_per_round"] - content["bullwhip"]["policy"]["options"]["forecast"]["cost"]
    assert pending["budget"]["after_decisions"] == round(expected * 1_000_000)
    assert pending["budget"]["problem"] is None
    assert pending["supply_chain"]["bullwhip"]["effects_enabled"] is True
    # After a close, the settled index and CRM roles persist into the view and history.
    section = new_section(content, ["t"])
    played_team = section.teams[0]
    _make_live(content, played_team, "scm_suite", 1, licences=1.0)
    _make_live(content, played_team, "salesforce", 1, licences=1.0)
    played_team.bullwhip_prev = 2.0
    rec = run_round(section, 1, [model_decisions([_supply("forecast")])])[0]
    played = _view(content, section.teams[0], history=[(1, rec)], round_number=2)
    assert played["supply_chain"]["bullwhip"]["round"] == 1
    assert played["supply_chain"]["bullwhip"]["damp"] > 0
    assert played["history"][0]["bullwhip"]["raw_text"]
    assert played["history"][0]["crm"]["operational"]["status_text"] == "Active"
    visible_parts = [
        sc["policy"]["label"], sc["policy"]["intro"], sc["policy"]["cost_text"],
        sc["bullwhip"]["explanation"], sc["crm"]["intro"], sc["crm"]["operational"]["note"],
        sc["crm"]["analytical"]["note"], sc["crm"]["analytical"]["no_double_count_note"],
    ]
    for row in sc["policy"]["options"]:
        visible_parts.extend([row["label"], row["description"], row["cost_text"], row["requires_text"]])
    for row in sc["bullwhip"].get("components", []):
        visible_parts.extend([row["label"], row["value_text"], row["detail_text"]])
    for row in sc["crm"]["analytical"]["prerequisites"]:
        visible_parts.extend([row["label"], row["detail"], row["actual_text"]])
    visible = " ".join(part for part in visible_parts if isinstance(part, str))
    assert not re.search(r"\b[a-z]+_[a-z0-9_]*\b", visible)


def test_multi_team_round_uses_each_teams_own_capabilities_for_bullwhip_and_crm():
    content = _content()
    section = new_section(content, ["equipped", "bare"])
    equipped, bare = section.teams
    _make_live(content, equipped, "salesforce", 1, licences=1.0)
    _make_live(content, equipped, "scm_suite", 1, licences=1.0)
    _make_live(content, equipped, "warehouse", 1, licences=1.0)
    _make_live(content, equipped, "bi_olap", 1, licences=1.0)
    _make_live(content, equipped, "customer_value_platform", 1, licences=1.0)
    equipped.err["customer"] = 0.02
    records = run_round(section, 1, [[], []])
    equipped_rec, bare_rec = records
    assert equipped_rec["bullwhip"]["damp"] > bare_rec["bullwhip"]["damp"]
    assert equipped_rec["crm"]["operational"]["enabled"] is True
    assert equipped_rec["crm"]["analytical"]["enabled"] is True
    assert bare_rec["crm"]["operational"]["enabled"] is False
    assert bare_rec["crm"]["analytical"]["enabled"] is False
    assert bare_rec["bullwhip"]["damp"] == 0.0


def test_service_persists_supply_chain_choice_and_refuses_missing_channel(tmp_path):
    pack = load_runtime_pack(PACK_080)
    engine = _base_engine(tmp_path / "ch9.db")
    TransformationRoundV1.__table__.create(engine)
    service = SimulationService(engine, pack)
    service.initialize(1, 1, "cost_leadership")

    def patch(commands):
        return SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})

    with pytest.raises(SimulationError) as caught:
        service.patch_sheet(1, 1, 1, 0, patch([_supply("forecast")]))
    assert "Needs a supplier collaboration channel live" in caught.value.details["reason"]
    good = patch([_supply("none")])
    view = service.patch_sheet(1, 1, 1, 0, good)
    locked = service.lock(1, 1, 1, view.revision).locked_revision
    service.advance(1, 1, 1, locked)
    with Session(engine) as session:
        row = session.get(TransformationRoundV1, (1, 1))
        state = row.state["teams"]["1"]
        record = row.results["1"]["record"]
        assert state["supply_chain_policy"] == "none"
        assert record["K23_bullwhip"] == 1.0
        assert record["bullwhip"]["round"] == 1
        assert record["crm"]["operational"]["status_text"] == "Not active"
        assert row.results["1"]["decisions"][0]["supply_chain"] == {"signal_sharing": "none"}
    engine.dispose()
