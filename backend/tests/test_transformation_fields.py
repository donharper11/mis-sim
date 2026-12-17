"""Rich optional decision fields from design/09 S35/S36/S40/S44.

Add-ons are a shared set of component add-on sliders (0-100) plus training program design
and rollout assets. These fields are optional on model_buy. Absent or neutral values
reproduce the calibrated design/10 model exactly; chosen values move cost, adoption,
capability use and therefore the KPIs and balanced scorecard.
"""

from __future__ import annotations

import copy
from pathlib import Path

import pytest

from app.api.words import unit_label
from app.simulation.content import load_runtime_pack
from app.simulation.types import CommandV1
from app.transformation.model import (
    apply_decisions,
    check_content,
    effective_use,
    load_content,
    new_section,
    new_team,
    run_round,
    script_decisions,
    update_data_quality,
)
from app.transformation.present import build_student_view
from app.transformation.runtime import _known, model_decisions

PACK = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation"
CORE_ADDONS = {"integration", "analytics", "automation", "security"}


def _content():
    return load_content(PACK)


def _buy(**extra):
    command = {"key": "buy_hubspot", "op": "model_buy", "option": "hubspot", "rollout": "basic",
               "train": 0.8, "licences": 1.0, "cutover": "phased"}
    command.update(extra)
    return command


def _neutral():
    return {
        "tier": "standard", "addons": {},
        "training_format": "class", "training_provider": "hr", "training_hours": 12,
        "training_practice": 40, "training_coach": 20,
        "rollout_redesign": 0, "rollout_rights": 0, "rollout_project_team": 0,
        "rollout_sponsor": 0, "rollout_power_users": 0, "rollout_incentives": 0,
    }


def _probe(option="hubspot", **extra):
    content = _content()
    team = new_team(content, "probe")
    decision = _buy(option=option, **extra)
    apply_decisions(content, team, 1, model_decisions([decision]))
    update_data_quality(content, team, 2)
    E, fit = effective_use(content, team, 2)
    return team, E, fit


def test_model_buy_accepts_rich_fields_and_rejects_bad_values():
    command = CommandV1.model_validate(_buy(**{**_neutral(), "addons": {"analytics": 60, "security": 40}}))
    assert command.addons == {"analytics": 60, "security": 40}
    assert command.tier == "standard"
    assert command.training_hours == 12
    assert command.rollout_sponsor == 0
    for patch, message in (
        ({"tier": "gold"}, "tier"),
        ({"training_format": "podcast"}, "training_format"),
        ({"training_provider": "agency"}, "training_provider"),
        ({"training_hours": 1}, "training_hours"),
        ({"training_hours": 41}, "training_hours"),
        ({"training_practice": 101}, "training_practice"),
        ({"training_coach": -1}, "training_coach"),
        ({"rollout_sponsor": 101}, "rollout_sponsor"),
        ({"rollout_redesign": -1}, "rollout_redesign"),
        ({"addons": {"analytics": -1}}, "addon levels"),
        ({"addons": {"analytics": 101}}, "addon levels"),
        ({"addons": {"analytics": 3.5}}, "integer"),
        ({"addons": {f"addon_{i}": 10 for i in range(11)}}, "up to 10"),
        ({"features": ["analytics"]}, "Extra inputs"),
        ({"not_a_model_field": 3}, "Extra inputs"),
    ):
        with pytest.raises(ValueError, match=message):
            CommandV1.model_validate(_buy(**patch))
    with pytest.raises(ValueError, match="fields not allowed"):
        CommandV1.model_validate({"key": "audit_vendor", "op": "model_data", "action": "audit", "entity": "vendor", "tier": "advanced"})


def test_model_decisions_carries_fields_and_pack_refuses_unknown_or_inapplicable_addons():
    content = _content()
    raw = _buy(**{**_neutral(), "tier": "advanced", "addons": {"analytics": 60, "security": 40},
                  "rollout_sponsor": 40, "training_format": "vendor"})
    decisions = model_decisions([raw])
    assert decisions[0]["tier"] == "advanced"
    assert decisions[0]["addons"] == {"analytics": 60, "security": 40}
    assert decisions[0]["rollout_sponsor"] == 40
    assert decisions[0]["training_format"] == "vendor"
    _known(content, decisions)
    with pytest.raises(ValueError, match="not an add-on"):
        _known(content, [{**decisions[0], "addons": {"unknown_addon": 50}}])
    with pytest.raises(ValueError, match="not available"):
        _known(content, [{**decisions[0], "buy": "cloud", "addons": {"mobile_portal": 50}}])
    with pytest.raises(ValueError, match="between 0 and 100"):
        _known(content, [{**decisions[0], "addons": {"analytics": 150}}])
    with pytest.raises(ValueError, match="tier"):
        _known(content, [{**decisions[0], "tier": "gold"}])
    with pytest.raises(ValueError, match="training format"):
        _known(content, [{**decisions[0], "training_format": "podcast"}])
    with pytest.raises(ValueError, match="training provider"):
        _known(content, [{**decisions[0], "training_provider": "agency"}])


def test_addon_catalog_is_shared_and_only_mobile_portal_is_excluded_on_platform():
    content = _content()
    addons = content["decision_fields"]["addons"]
    assert set(addons) == CORE_ADDONS | {"mobile_portal"}
    for key in CORE_ADDONS:
        assert addons[key]["exclude_needs"] == []
    assert addons["mobile_portal"]["exclude_needs"] == [1]
    for key, row in addons.items():
        assert row["description"].strip()
        assert row["levels"][0]["min"] == 1 and row["levels"][-1]["max"] == 100
        assert all(band["label"] and band["description"] for band in row["levels"])
    # A cloud platform (need 1: servers/firewalls/platform) accepts every core addon and
    # refuses mobile_portal; a CRM application accepts all five.
    cloud = model_decisions([_buy(option="cloud", addons={k: 50 for k in CORE_ADDONS})])
    _known(content, cloud)
    hubspot = model_decisions([_buy(addons={"mobile_portal": 50})])
    _known(content, hubspot)


def _play(extra=None):
    content = _content()
    section = new_section(content, ["competent"])
    for t in range(1, content["rounds"] + 1):
        ds = copy.deepcopy(script_decisions(content, "competent", t))
        if extra:
            for decision in ds:
                if "buy" in decision:
                    extra(decision)
        run_round(section, t, [ds])
    return section.teams[0]


def test_explicit_neutral_fields_reproduce_the_calibrated_model_exactly():
    base = _play()
    neutral = _play(lambda d: d.update(_neutral()))
    assert base.rev == neutral.rev
    assert base.spend == neutral.spend
    assert base.spend_lines == neutral.spend_lines
    assert base.rows == neutral.rows
    assert base.kpi_hist == neutral.kpi_hist


def test_tiers_change_cost_and_capability_effect():
    standard, e_std, _ = _probe(**_neutral())
    basic, e_basic, _ = _probe(**{**_neutral(), "tier": "basic"})
    advanced, e_adv, _ = _probe(**{**_neutral(), "tier": "advanced"})
    premium, e_prem, _ = _probe(**{**_neutral(), "tier": "premium"})
    assert basic.spend < standard.spend < advanced.spend < premium.spend
    assert sum(e_basic.values()) < sum(e_std.values()) < sum(e_adv.values()) < sum(e_prem.values())
    assert all(0.0 <= value <= 1.0 for e in (e_basic, e_std, e_adv, e_prem) for value in e.values())


def test_addon_slider_levels_change_cost_and_capability_linearly():
    base, e_base, _ = _probe(**_neutral())
    zero, e_zero, _ = _probe(**{**_neutral(), "addons": {"analytics": 0}})
    assert zero.spend == base.spend and e_zero == e_base
    low, e_low, _ = _probe(**{**_neutral(), "addons": {"analytics": 30}})
    high, e_high, _ = _probe(**{**_neutral(), "addons": {"analytics": 70}})
    maxed, e_max, _ = _probe(**{**_neutral(), "addons": {"analytics": 100}})
    spends = [base.spend, low.spend, high.spend, maxed.spend]
    assert spends == sorted(spends) and spends[0] < spends[1] < spends[2] < spends[3]
    assert e_base.get("reporting_olap", 0) < e_low.get("reporting_olap", 0) < e_high.get("reporting_olap", 0) < e_max.get("reporting_olap", 0)
    assert (low.spend - base.spend) < (high.spend - base.spend) < (maxed.spend - base.spend)
    assert all(0.0 <= value <= 1.0 for e in (e_low, e_high, e_max) for value in e.values())


def test_core_addons_apply_to_platform_and_applications_and_capabilities_stay_bounded():
    content = _content()
    plain, e_plain, _ = _probe(option="cloud", **_neutral())
    cloud, e_cloud, _ = _probe(option="cloud", **{**_neutral(), "addons": {k: 100 for k in CORE_ADDONS}})
    assert cloud.spend > plain.spend
    assert e_cloud["platform_redundancy"] > 0 and e_cloud["it_monitoring"] > 0
    assert e_cloud["data_integration"] > 0 and e_cloud["reporting_olap"] > 0
    ignored, e_ignored, _ = _probe(option="cloud", **{**_neutral(), "addons": {"mobile_portal": 100}})
    assert ignored.spend == plain.spend
    assert e_ignored.get("customer_portal", 0) == e_plain.get("customer_portal", 0)
    maxed, e_max, _ = _probe(**{**_neutral(), "addons": {k: 100 for k in content["decision_fields"]["addons"]}})
    assert maxed.spend > plain.spend
    assert all(0.0 <= value <= 1.0 for value in e_max.values())
    assert 0.0 <= maxed.adopt["hubspot"] <= 1.0


def test_training_program_fields_change_cost_and_adoption():
    base, e_base, _ = _probe(**_neutral())
    rich, e_rich, _ = _probe(**{**_neutral(), "training_format": "vendor", "training_provider": "integrator",
                                "training_hours": 24, "training_practice": 70, "training_coach": 50})
    thin, e_thin, _ = _probe(**{**_neutral(), "training_format": "online", "training_provider": "hr",
                                "training_hours": 6, "training_practice": 10, "training_coach": 0})
    assert rich.spend_lines["training"] > base.spend_lines["training"] > thin.spend_lines["training"]
    assert rich.adopt["hubspot"] > base.adopt["hubspot"] > thin.adopt["hubspot"]
    assert sum(e_rich.values()) > sum(e_base.values()) > sum(e_thin.values())


def test_rollout_complementary_assets_cost_and_improve_adoption_and_capture():
    base, e_base, _ = _probe(**_neutral())
    rich, e_rich, _ = _probe(**{**_neutral(), "rollout_sponsor": 60, "rollout_power_users": 60,
                                "rollout_incentives": 40, "rollout_redesign": 40, "rollout_rights": 40})
    assert rich.spend_lines["rollout assets"] > 0
    assert rich.spend > base.spend
    assert rich.adopt["hubspot"] > base.adopt["hubspot"]
    assert sum(e_rich.values()) > sum(e_base.values())
    project, _e, _ = _probe(**{**_neutral(), "rollout_project_team": 100})
    assert project.spend_lines["rollout assets"] == pytest.approx(_content()["decision_fields"]["rollout_assets"]["project_team"]["cost_max"])
    maxed, e_max, _ = _probe(**{**_neutral(), "tier": "premium", "training_format": "vendor",
                                "training_provider": "integrator", "training_hours": 40,
                                "training_practice": 100, "training_coach": 100,
                                "rollout_redesign": 100, "rollout_rights": 100,
                                "rollout_project_team": 100, "rollout_sponsor": 100,
                                "rollout_power_users": 100, "rollout_incentives": 100})
    assert all(0.0 <= value <= 1.0 for value in e_max.values())
    assert 0.0 <= maxed.adopt["hubspot"] <= 1.0


def test_student_view_exposes_addon_levels_costs_and_no_effect_weights():
    pack = load_runtime_pack(PACK)
    content = pack.transformation
    labels = {unit: unit_label(pack, unit) for unit in content["units"]}
    team = new_team(content, "view")
    base = _buy()
    rich = _buy(**{**_neutral(), "tier": "advanced", "addons": {"analytics": 60, "security": 40},
                   "training_format": "vendor", "training_hours": 20, "rollout_sponsor": 40})
    plain_view = build_student_view(content, round_number=1, revision=0, locked=False, commands=[base], team=team, history=[], unit_labels=labels)
    rich_view = build_student_view(content, round_number=1, revision=0, locked=False, commands=[rich], team=team, history=[], unit_labels=labels)
    fields = rich_view["decision_fields"]
    assert {row["key"] for row in fields["tiers"]} == {"basic", "standard", "advanced", "premium"}
    assert {row["key"] for row in fields["addons"]} == CORE_ADDONS | {"mobile_portal"}
    assert "application_features" not in fields and "infrastructure_modules" not in fields
    analytics = next(row for row in fields["addons"] if row["key"] == "analytics")
    assert analytics["capex"] > 0 and analytics["opex"] > 0
    assert analytics["levels"][0]["min"] == 1 and analytics["levels"][-1]["max"] == 100
    assert all("description" in band for band in analytics["levels"])
    assert "caps" not in analytics and "effect_multiplier" not in analytics
    mobile = next(row for row in fields["addons"] if row["key"] == "mobile_portal")
    assert mobile["exclude_needs"] == [1]
    assert {row["key"] for row in fields["training"]["formats"]} == {"class", "online", "vendor", "job"}
    assert fields["training"]["baseline"]["hours"] == 12
    assert "effect_multiplier" not in fields["training"]["formats"][0]
    assert "cost_multiplier" in fields["training"]["formats"][0]
    assert set(fields["training"]["levels"]) == {"hours", "practice", "coach"}
    assert {row["key"] for row in fields["rollout_assets"]} == {"redesign", "rights", "project_team", "sponsor", "power_users", "incentives"}
    assert rich_view["budget"]["problem"] is None
    assert rich_view["budget"]["after_decisions"] < plain_view["budget"]["after_decisions"]
    assert rich_view["decisions"][0]["tier"] == "advanced"
    assert rich_view["decisions"][0]["addons"] == {"analytics": 60, "security": 40}


def test_pack_validation_refuses_bad_decision_fields():
    content = _content()
    broken = {**content, "decision_fields": {**content["decision_fields"], "tiers": {}}}
    with pytest.raises(ValueError, match="tiers"):
        check_content(broken)
    bad_addon = {**content, "decision_fields": {**content["decision_fields"], "addons": {
        **content["decision_fields"]["addons"],
        "analytics": {**content["decision_fields"]["addons"]["analytics"], "caps": {"ghost_cap": 0.1}},
    }}}
    with pytest.raises(ValueError, match="unknown capability"):
        check_content(bad_addon)
    bad_bands = {**content, "decision_fields": {**content["decision_fields"], "addons": {
        **content["decision_fields"]["addons"],
        "analytics": {**content["decision_fields"]["addons"]["analytics"],
                      "levels": [{"min": 1, "max": 50, "label": "Basic", "description": "x"},
                                 {"min": 60, "max": 100, "label": "High", "description": "y"}]},
    }}}
    with pytest.raises(ValueError, match="without gaps"):
        check_content(bad_bands)
    bad_exclusion = {**content, "decision_fields": {**content["decision_fields"], "addons": {
        **content["decision_fields"]["addons"],
        "analytics": {**content["decision_fields"]["addons"]["analytics"], "exclude_needs": [99]},
    }}}
    with pytest.raises(ValueError, match="exclude_needs"):
        check_content(bad_exclusion)
    bad_training = {**content, "decision_fields": {**content["decision_fields"], "training": {
        **content["decision_fields"]["training"], "baseline": {"format": "podcast", "provider": "hr", "hours": 12, "practice": 40, "coach": 20},
    }}}
    with pytest.raises(ValueError, match="baseline"):
        check_content(bad_training)
