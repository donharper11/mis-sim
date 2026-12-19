"""Pack 0.8.0 C16-7: Chapter 5 IT Lab (LB-01..LB-04) lifecycle, replay and effects."""

from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).parent))
from test_quellis_pack import _engine as _base_engine  # noqa: E402

from app.simulation.content import load_runtime_pack  # noqa: E402
from app.simulation.service import SimulationService  # noqa: E402
from app.simulation.types import CommandV1, SheetPatchV1  # noqa: E402
from app.transformation import lab  # noqa: E402
from app.transformation.model import (  # noqa: E402
    DecisionError,
    _check_lab,
    apply_decisions,
    check_content,
    load_content,
    new_section,
    new_team,
    run_round,
    run_scripts,
)
from app.transformation.models import TransformationRoundV1  # noqa: E402
from app.transformation.present import build_student_view  # noqa: E402
from app.transformation.runtime import _known, model_decisions, team_from_json, team_to_json  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PACK_070 = ROOT / "backend" / "packs" / "quellis_transformation"
PACK_080 = ROOT / "backend" / "packs" / "quellis_transformation_080"


def _content():
    return load_content(PACK_080)


def _view(content, team, commands=None, history=None, round_number=1):
    return build_student_view(
        content, round_number=round_number, revision=0, locked=False,
        commands=commands or [], team=team, history=history or [],
        unit_labels={unit: unit.replace("_", " ").title() for unit in content["units"]},
    )


def _lab(module, action, config=None):
    item = {"module": module, "action": action}
    if config is not None:
        item["config"] = config
    return {"lab": item}


def _live(team, option_key, go_live=1):
    team.golive[option_key] = go_live
    team.buy[option_key] = {
        "buy": option_key, "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang",
    }


def _buy_command(module, action, config=None):
    suffix = {"buy": "1_buy", "configure": "2_configure", "test": "3_test", "deploy": "4_deploy"}[action]
    command = {"key": f"lab_{module}_{suffix}", "op": "model_lab", "module": module, "action": action}
    if config is not None:
        command["lab_config"] = config
    return command


def test_pack_080_lab_schema_edge_kit_and_070_untouched():
    old, new = load_content(PACK_070), _content()
    assert "lab" not in old
    assert "edge_kit" not in old["options"]
    edge = new["options"]["edge_kit"]
    assert edge["name"] == "Edge box and sensor kit"
    assert edge["asset_class"] == "infrastructure"
    assert edge["capex"] == 0.08 and edge["opex"] == 0.006 and edge["lead"] == 1
    assert set(edge["system_roles"]) == {"tps", "mis"}
    assert edge["caps"] == {"it_monitoring": 0.25, "quality_spc": 0.12}
    block = new["lab"]
    assert [row["key"] for row in block["lifecycle"]] == ["pending", "in_lab", "tested", "deployed"]
    assert {key: row["code"] for key, row in block["modules"].items()} == {
        "lb01_virtualization": "LB-01", "lb02_edge_box": "LB-02",
        "lb03_edge_vision": "LB-03", "lb04_quantum": "LB-04",
    }
    assert block["modules"]["lb01_virtualization"]["requires"]["options"] == ["onprem", "hybrid_plat"]
    assert block["modules"]["lb02_edge_box"]["requires"]["options"] == ["edge_kit"]
    assert block["modules"]["lb03_edge_vision"]["requires"]["deployed"] == ["lb02_edge_box"]
    assert block["modules"]["lb04_quantum"]["requires"]["objectives"] == ["innovation"]
    assert block["modules"]["lb04_quantum"]["requires"]["jobs"] == 1
    assert block["modules"]["lb01_virtualization"]["costs"] == {"purchase": 0.04, "os_windows": 0.02, "os_rhel": 0.015, "ha": 0.03}
    check_content(new)
    broken = copy.deepcopy(new)
    broken["lab"]["modules"].pop("lb04_quantum")
    with pytest.raises(ValueError, match="LB-01, LB-02, LB-03 and LB-04"):
        _check_lab(broken)
    broken = copy.deepcopy(new)
    broken["lab"]["modules"]["lb03_edge_vision"]["requires"]["deployed"] = ["lb_missing"]
    with pytest.raises(ValueError, match="unknown lab module"):
        _check_lab(broken)
    broken = copy.deepcopy(new)
    broken["lab"]["modules"]["lb01_virtualization"]["fields"]["workloads"]["default"] = 9
    with pytest.raises(ValueError, match="min <= default <= max"):
        _check_lab(broken)
    broken = copy.deepcopy(new)
    broken["lab"]["modules"]["lb04_quantum"]["effects"]["breakthrough"]["K99_fake"] = 0.1
    with pytest.raises(ValueError, match="invalid KPI effect"):
        _check_lab(broken)


def test_neutral_parity_080_reproduces_070_and_070_rejects_lab():
    old, new = load_content(PACK_070), _content()
    a, b = run_scripts(old, ["competent", "median", "negligent"]).teams, run_scripts(new, ["competent", "median", "negligent"]).teams
    for left, right in zip(a, b):
        for key in ("rev", "gm", "op", "spend", "budget_left", "inv", "fill", "churn_prev", "last_demand", "last_order"):
            assert math.isclose(getattr(left, key), getattr(right, key), rel_tol=1e-11, abs_tol=1e-11), (left.name, key)
        assert left.rows == right.rows
        assert left.spend_lines == right.spend_lines
        assert all("lab" not in row for row in right.kpi_hist)
        assert all("lab" not in row for row in left.kpi_hist)
    assert round(b[0].kpi_hist[-1]["firm_score"] * 100, 1) == 81.7
    assert round(b[1].kpi_hist[-1]["firm_score"] * 100, 1) == 49.6
    assert round(b[2].kpi_hist[-1]["firm_score"] * 100, 1) == 24.8
    with pytest.raises(DecisionError, match="does not include the IT Lab"):
        _known(old, [{"lab": {"module": "lb01_virtualization", "action": "buy"}}])
    assert "lab" not in _view(old, new_team(old, "old"))


def test_command_validation_and_lb01_lifecycle_costs_config_change_and_effects():
    content = _content()
    command = CommandV1.model_validate(_buy_command("lb01_virtualization", "configure", {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2}))
    assert command.module == "lb01_virtualization" and command.action == "configure"
    assert command.lab_config["ha"] is True
    with pytest.raises(Exception):
        CommandV1.model_validate({"key": "lab_bad", "op": "model_lab", "module": "lb01_virtualization", "action": "fly"})
    decisions = model_decisions([
        _buy_command("lb01_virtualization", "buy"),
        _buy_command("lb01_virtualization", "configure", {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2}),
    ])
    assert decisions == [
        {"lab": {"module": "lb01_virtualization", "action": "buy"}},
        {"lab": {"module": "lb01_virtualization", "action": "configure", "config": {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2}}},
    ]
    # LB-01 requires a live owned/hybrid platform.
    blocked = new_team(content, "blocked")
    with pytest.raises(DecisionError, match="LB-01 is blocked"):
        apply_decisions(content, blocked, 2, [_lab("lb01_virtualization", "buy")])
    assert blocked.lab == {} and "lab LB-01" not in blocked.spend_lines
    # With a live platform: Pending (paid, no effect) -> In lab -> Tested -> Deployed.
    team = new_team(content, "ready")
    _live(team, "onprem", 1)
    apply_decisions(content, team, 2, [_lab("lb01_virtualization", "buy")])
    entry = team.lab["lb01_virtualization"]
    assert entry["status"] == "pending" and entry["config"]["os"] == "ubuntu"
    assert team.spend_lines["lab LB-01"] == pytest.approx(0.04)
    with pytest.raises(DecisionError, match="save a configuration"):
        apply_decisions(content, team, 2, [_lab("lb01_virtualization", "test")])
    apply_decisions(content, team, 2, [_lab("lb01_virtualization", "configure", {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2})])
    assert entry["status"] == "in_lab"
    assert team.spend_lines["lab LB-01"] == pytest.approx(0.07)  # + ha 0.03
    with pytest.raises(DecisionError, match="before deploying"):
        apply_decisions(content, team, 2, [_lab("lb01_virtualization", "deploy")])
    apply_decisions(content, team, 2, [_lab("lb01_virtualization", "test")])
    assert entry["status"] == "tested" and entry["last_replay"]["passed"] is True
    assert entry["last_replay"]["results"][1]["status"] == "passed"
    apply_decisions(content, team, 2, [_lab("lb01_virtualization", "deploy")])
    assert entry["status"] == "deployed" and entry["deployed_round"] == 2
    # Pending/In lab no effect; deployed this round has no effect until next round.
    sec = new_section(content, ["lab"])
    sec.teams = [team]
    rec2 = run_round(sec, 2, [[]])[0]
    assert rec2["lab"][0]["status"] == "deployed" and rec2["lab"][0]["applied"] is False
    assert "effects start from round 3" in rec2["lab"][0]["effect_note"]
    rec3 = run_round(sec, 3, [[]])[0]
    assert rec3["lab"][0]["applied"] is True
    assert rec3["why"]["K18_uptime"]["lab_delta"] == pytest.approx(0.005)
    assert rec3["why"]["K16_close_days"]["lab_delta"] == pytest.approx(-0.32)
    assert rec3["why"]["K3_cost_kwh"]["lab_delta"] < 0
    # A configuration change after test clears Tested; after deployed it also stops the effect.
    apply_decisions(content, team, 4, [_lab("lb01_virtualization", "configure", {"os": "windows", "ha": True, "workloads": 2, "hosts": 2})])
    assert entry["status"] == "in_lab" and entry["tested_config"] is None and entry["deployed_round"] is None
    assert team.spend_lines["lab LB-01"] == pytest.approx(0.09)  # windows 0.02 incremental over ha 0.03
    # No refund when switching back to free Ubuntu.
    apply_decisions(content, team, 4, [_lab("lb01_virtualization", "configure", {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2})])
    assert team.spend_lines["lab LB-01"] == pytest.approx(0.09)
    rec4 = run_round(sec, 4, [[]])[0]
    assert rec4["lab"][0]["applied"] is False and "In lab" in rec4["lab"][0]["effect_note"]
    # LB-01 with HA off and Linux still has lower uptime but the green saving.
    plain = new_team(content, "plain")
    _live(plain, "onprem", 1)
    apply_decisions(content, plain, 2, [
        _lab("lb01_virtualization", "buy"),
        _lab("lb01_virtualization", "configure", {"os": "ubuntu", "ha": False, "workloads": 1, "hosts": 2}),
        _lab("lb01_virtualization", "test"),
        _lab("lb01_virtualization", "deploy"),
    ])
    replay = plain.lab["lb01_virtualization"]["last_replay"]
    assert replay["passed"] is False and replay["results"][1]["status"] == "failed"
    sec2 = new_section(content, ["p"])
    sec2.teams = [plain]
    r3 = run_round(sec2, 3, [[]])[0]
    assert r3["why"]["K18_uptime"]["lab_delta"] == pytest.approx(0.002)


def test_lb02_edge_box_prerequisites_costs_replay_and_real_effects():
    content = _content()
    team = new_team(content, "edge")
    with pytest.raises(DecisionError, match="LB-02 is blocked"):
        apply_decisions(content, team, 2, [_lab("lb02_edge_box", "buy")])
    _live(team, "edge_kit", 1)
    apply_decisions(content, team, 2, [
        _lab("lb02_edge_box", "buy"),
        _lab("lb02_edge_box", "configure", {"sensors": 2, "processing": "edge", "data_mode": "alerts", "threshold": 84}),
    ])
    entry = team.lab["lb02_edge_box"]
    assert entry["status"] == "in_lab"
    assert team.spend_lines["lab LB-02"] == pytest.approx(0.03)  # purchase .02 + extra sensor .01
    replay = lab.replay_result(content, "lb02_edge_box", entry["config"])
    assert replay["caught"] == 3 and replay["false_alarms"] == 0 and replay["passed"] is True
    apply_decisions(content, team, 2, [_lab("lb02_edge_box", "test"), _lab("lb02_edge_box", "deploy")])
    assert entry["status"] == "deployed" and entry["deployed_round"] == 2
    sec = new_section(content, ["edge"])
    sec.teams = [team]
    rec2 = run_round(sec, 2, [[]])[0]
    assert rec2["lab"][0]["applied"] is False
    rec3 = run_round(sec, 3, [[]])[0]
    assert rec3["lab"][0]["applied"] is True
    assert rec3["why"]["K18_uptime"]["lab_delta"] == pytest.approx(0.004)
    assert rec3["why"]["K11_yield"]["lab_delta"] == pytest.approx(0.002)
    assert rec3["why"]["K10_warranty"]["lab_delta"] == pytest.approx(-0.25)
    # Cloud processing misses the storm scenario; tight threshold causes a false alarm.
    poor = {"sensors": 1, "processing": "cloud", "data_mode": "raw", "threshold": 80}
    poor_replay = lab.replay_result(content, "lb02_edge_box", poor)
    assert poor_replay["caught"] == 1 and poor_replay["false_alarms"] == 1 and poor_replay["passed"] is False
    effects, note = lab.active_effects_for(content, "lb02_edge_box", poor, 3, 2)
    assert effects["K18_uptime"] == pytest.approx(0.004 * 1 / 3 - 0.001)
    assert "1 of 3" in note
    # Config validation refuses bad values.
    with pytest.raises(lab.LabError, match="between 80 and 95"):
        lab.normalize_config(content, "lb02_edge_box", {"threshold": 99})


def test_lb03_requires_lb02_deployed_costs_deterministic_confusion_and_effects():
    content = _content()
    team = new_team(content, "vision")
    _live(team, "edge_kit", 1)
    with pytest.raises(DecisionError, match="LB-03 is blocked"):
        apply_decisions(content, team, 2, [_lab("lb03_edge_vision", "buy")])
    # Deploy LB-02 at round 2 so LB-03 becomes available in round 3.
    apply_decisions(content, team, 2, [
        _lab("lb02_edge_box", "buy"),
        _lab("lb02_edge_box", "configure", {"sensors": 2, "processing": "edge", "data_mode": "alerts", "threshold": 84}),
        _lab("lb02_edge_box", "test"),
        _lab("lb02_edge_box", "deploy"),
    ])
    with pytest.raises(DecisionError, match="LB-03 is blocked"):
        apply_decisions(content, team, 2, [_lab("lb03_edge_vision", "buy")])
    apply_decisions(content, team, 3, [
        _lab("lb03_edge_vision", "buy"),
        _lab("lb03_edge_vision", "configure", {"model_size": "medium", "hardware": "npu", "threshold": 50, "labeled_images": 2000, "retrained": True}),
        _lab("lb03_edge_vision", "test"),
        _lab("lb03_edge_vision", "deploy"),
    ])
    entry = team.lab["lb03_edge_vision"]
    assert entry["status"] == "deployed"
    assert team.spend_lines["lab LB-03"] == pytest.approx(0.02 + 0.006 + 0.005)  # purchase + NPU + retrain
    good = entry["last_replay"]
    small = lab.replay_result(content, "lb03_edge_vision", {"model_size": "small", "hardware": "cpu", "threshold": 50, "labeled_images": 0, "retrained": False})
    large_cpu = lab.replay_result(content, "lb03_edge_vision", {"model_size": "large", "hardware": "cpu", "threshold": 50, "labeled_images": 0, "retrained": False})
    assert small["caught"] == 234 and small["scrapped"] == 912 and small["missed"] == 66
    assert large_cpu["unchecked"] == round(10000 * (1 - 0.8 / 12))
    assert good["caught"] == 268 and good["missed"] == 32 and good["scrapped"] == 598
    assert good["caught"] > small["caught"] and good["scrapped"] < small["scrapped"]
    assert good["effective_quality"] > small["effective_quality"]
    # Retraining requires at least 500 labelled images.
    with pytest.raises(DecisionError, match="label at least 500"):
        apply_decisions(content, team, 3, [_lab("lb03_edge_vision", "configure", {"retrained": True, "labeled_images": 100})])
    # Effects apply from the round after deployment.
    sec = new_section(content, ["vision"])
    sec.teams = [team]
    rec3 = run_round(sec, 3, [[]])[0]
    assert rec3["lab"][1]["applied"] is False
    rec4 = run_round(sec, 4, [[]])[0]
    assert rec4["lab"][1]["applied"] is True
    lb03_row = rec4["lab"][1]
    assert lb03_row["kpi_effects"]["K11_yield"] == pytest.approx(0.004 * good["effective_quality"])
    assert lb03_row["kpi_effects"]["K10_warranty"] == pytest.approx(-0.35 * good["effective_quality"])
    assert rec4["why"]["K11_yield"]["lab_delta"] == pytest.approx(0.002 + 0.004 * good["effective_quality"])
    assert rec4["why"]["K10_warranty"]["lab_delta"] == pytest.approx(-0.25 - 0.35 * good["effective_quality"])
    assert rec4["why"]["K3_cost_kwh"]["lab_delta"] == pytest.approx(0.0002 * good["scrapped"])


def test_lb04_innovation_gate_cloud_jobs_grover_replay_and_two_round_pilot():
    content = _content()
    gated = new_team(content, "gated")
    with pytest.raises(DecisionError, match="LB-04 is blocked"):
        apply_decisions(content, gated, 2, [_lab("lb04_quantum", "buy")])
    team = new_team(content, "quantum")
    team.objectives = ["innovation"]
    apply_decisions(content, team, 2, [
        _lab("lb04_quantum", "buy"),
        _lab("lb04_quantum", "configure", {"service": "braket", "qubits": 6, "steps": 8, "shots": 100}),
    ])
    entry = team.lab["lb04_quantum"]
    assert entry["status"] == "in_lab" and entry["jobs_run"] == 0
    with pytest.raises(DecisionError, match="run a last-quarter test|Submit at least one cloud quantum job|before deploying"):
        apply_decisions(content, team, 2, [_lab("lb04_quantum", "deploy")])
    # Test submits a real cloud job and charges its cost.
    apply_decisions(content, team, 2, [_lab("lb04_quantum", "test")])
    assert entry["status"] == "tested" and entry["jobs_run"] == 1
    assert team.spend_lines["lab LB-04"] == pytest.approx(0.01)
    assert team.spend_lines["lab LB-04 cloud job"] == pytest.approx(0.004)
    job = entry["last_job"]
    assert job["candidates"] == 64 and job["shots"] == 100 and job["service"] == "braket"
    expected_theta = math.asin(1 / math.sqrt(64))
    expected_prob = math.sin((2 * 8 + 1) * expected_theta) ** 2
    assert job["answer_probability"] == pytest.approx(expected_prob)
    assert job["answer_hits"] == round(100 * expected_prob)
    # A second cloud job costs again; deploy needs one job and a test.
    apply_decisions(content, team, 2, [_lab("lb04_quantum", "test"), _lab("lb04_quantum", "deploy")])
    assert entry["jobs_run"] == 2 and entry["status"] == "deployed" and entry["deployed_round"] == 2
    # Replay is deterministic and overshooting optimal steps reduces the answer probability.
    peak = lab.replay_result(content, "lb04_quantum", {"service": "braket", "qubits": 8, "steps": 13, "shots": 100})  # ~pi/4*sqrt(256)
    overshoot = lab.replay_result(content, "lb04_quantum", {"service": "braket", "qubits": 8, "steps": 26, "shots": 100})
    assert peak["answer_probability"] > 0.9 and overshoot["answer_probability"] < 0.2
    assert peak["answer_probability"] > overshoot["answer_probability"]
    # Two-round pilot runs rounds 3 and 4, then expires round 5.
    sec = new_section(content, ["quantum"])
    sec.teams = [team]
    r2 = run_round(sec, 2, [[]])[0]
    assert r2["lab"][0]["applied"] is False
    r3 = run_round(sec, 3, [[]])[0]
    r4 = run_round(sec, 4, [[]])[0]
    r5 = run_round(sec, 5, [[]])[0]
    outcome = lab.pilot_outcome(content, entry, team=team)
    assert r3["lab"][0]["applied"] is (True if outcome["breakthrough"] else False)
    assert r4["lab"][0]["applied"] is (True if outcome["breakthrough"] else False)
    assert r5["lab"][0]["applied"] is False and "pilot completed" in r5["lab"][0]["effect_note"].lower()
    if outcome["breakthrough"]:
        assert r3["why"]["K11_yield"]["lab_delta"] == pytest.approx(0.004)
    # Find deterministic seeds with and without a breakthrough.
    hits, misses = [], []
    for i in range(120):
        probe = new_team(content, f"probe-{i}")
        probe_entry = {"module": "lb04_quantum", "deployed_round": 2,
                       "config": {"service": "braket", "qubits": 6, "steps": 8, "shots": 100}}
        res = lab.pilot_outcome(content, probe_entry, team=probe)
        (hits if res["breakthrough"] else misses).append(probe.name)
    assert hits and misses  # chance is real but never guaranteed
    # A no-breakthrough pilot produces no KPI change.
    no_hit = next(name for name in misses)
    probe = new_team(content, no_hit)
    probe.lab["lb04_quantum"] = {
        "module": "lb04_quantum", "status": "deployed", "config": {"service": "braket", "qubits": 6, "steps": 8, "shots": 100},
        "purchased_round": 1, "tested_round": 1, "tested_config": {"service": "braket", "qubits": 6, "steps": 8, "shots": 100},
        "deployed_round": 1, "jobs_run": 1, "config_cost_paid": 0.0, "purchase_paid": 0.01, "last_replay": None, "last_job": None,
    }
    rec = run_round(new_section_with(content, probe), 2, [[]])[0]
    assert rec["lab"][0]["applied"] is False


def new_section_with(content, team):
    section = new_section(content, [team.name])
    section.teams = [team]
    return section


def test_student_view_lifecycle_prereqs_trial_commands_map_and_history():
    content = _content()
    fresh = new_team(content, "fresh")
    view = _view(content, fresh, round_number=2)
    pg = view["lab"]
    assert [row["key"] for row in pg["lifecycle"]] == ["pending", "in_lab", "tested", "deployed"]
    assert len(pg["modules"]) == 4
    assert {row["code"] for row in pg["modules"]} == {"LB-01", "LB-02", "LB-03", "LB-04"}
    for row in pg["modules"]:
        assert row["status"] == "not_started" and row["purchased"] is False
        assert row["can_buy"] is False and row["can_configure"] is False and row["can_test"] is False and row["can_deploy"] is False
        assert row["reasons"]
    lb02 = next(row for row in pg["modules"] if row["code"] == "LB-02")
    assert lb02["prerequisites"][0]["label"] == "Edge box and sensor kit live"
    assert lb02["prerequisites"][0]["passed"] is False
    lb04 = next(row for row in pg["modules"] if row["code"] == "LB-04")
    assert lb04["prerequisites"][0]["label"] == "Innovation objective selected"
    assert view["map"]["diagnostics"]["lab"]["summary_line"].startswith("LB-01: Not started")
    assert "lab" not in _view(load_content(PACK_070), new_team(load_content(PACK_070), "old"))  # 0.7 untouched

    # Trial view reflects pending sheet lab actions: Pending -> In lab -> Tested -> Deployed.
    team = new_team(content, "ready")
    _live(team, "onprem", 1)
    commands = [_buy_command("lb01_virtualization", "buy")]
    pending = _view(content, team, commands=commands, round_number=2)["lab"]
    row = next(item for item in pending["modules"] if item["code"] == "LB-01")
    assert row["status"] == "pending" and row["config_text"] != ""
    assert row["can_configure"] is True and row["can_test"] is False and row["can_deploy"] is False
    commands.append(_buy_command("lb01_virtualization", "configure", {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2}))
    configuring = _view(content, team, commands=commands, round_number=2)["lab"]
    row = next(item for item in configuring["modules"] if item["code"] == "LB-01")
    assert row["status"] == "in_lab" and row["can_test"] is True and row["can_deploy"] is False
    commands.append(_buy_command("lb01_virtualization", "test"))
    tested = _view(content, team, commands=commands, round_number=2)["lab"]
    row = next(item for item in tested["modules"] if item["code"] == "LB-01")
    assert row["status"] == "tested" and row["replay"]["passed"] is True and row["can_deploy"] is True
    commands.append(_buy_command("lb01_virtualization", "deploy"))
    deployed = _view(content, team, commands=commands, round_number=2)["lab"]
    row = next(item for item in deployed["modules"] if item["code"] == "LB-01")
    assert row["status"] == "deployed" and row["applied"] is False and row["effect_note"].startswith("Deployed; effects start")
    # Config change in a later round clears Tested/Deployed in the trial view.
    team.lab["lb01_virtualization"] = {
        "module": "lb01_virtualization", "status": "deployed", "config": {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2},
        "config_cost_paid": 0.03, "purchase_paid": 0.04, "purchased_round": 1, "tested_round": 1,
        "tested_config": {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2}, "deployed_round": 1,
        "jobs_run": 0, "last_replay": {"passed": True}, "last_job": None,
    }
    changed = _view(content, team, commands=[_buy_command("lb01_virtualization", "configure", {"os": "windows", "ha": True, "workloads": 2, "hosts": 2})], round_number=3)["lab"]
    row = next(item for item in changed["modules"] if item["code"] == "LB-01")
    assert row["status"] == "in_lab" and row["tested_round"] is None and row["deployed_round"] is None
    # History/debrief carries lab rows with replay and effects.
    sec = new_section(content, ["ready"])
    sec.teams = [team]
    rec = run_round(sec, 3, [[_lab("lb01_virtualization", "configure", {"os": "windows", "ha": True, "workloads": 2, "hosts": 2})]])[0]
    after = _view(content, sec.teams[0], history=[(3, rec)], round_number=4)
    assert after["history"][0]["lab"][0]["status"] == "in_lab"
    assert after["lab"]["modules"][0]["status"] == "in_lab"


def test_service_persists_lab_config_actions_and_closes_round(tmp_path):
    pack = load_runtime_pack(PACK_080)
    engine = _base_engine(tmp_path / "lab.db")
    TransformationRoundV1.__table__.create(engine)
    service = SimulationService(engine, pack)
    service.initialize(1, 1, "cost_leadership")

    def patch(commands):
        return SheetPatchV1.model_validate({"version": 1, "replace_categories": {"transformation": commands}})

    # Round 1: buy hybrid platform; close so it goes live in round 3.
    view = service.patch_sheet(1, 1, 1, 0, patch([
        {"key": "buy_hybrid_plat", "op": "model_buy", "option": "hybrid_plat", "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"},
    ]))
    locked = service.lock(1, 1, 1, view.revision).locked_revision
    service.advance(1, 1, 1, locked)
    # Round 2 is empty; hybrid platform has a 2-round lead, so LB-01 becomes available in round 3.
    view2 = service.patch_sheet(1, 1, 2, 0, patch([]))
    locked2 = service.lock(1, 1, 2, view2.revision).locked_revision
    service.advance(1, 1, 2, locked2)
    # Round 3: save full LB-01 lifecycle in the sheet; lab_config must persist.
    commands = [
        _buy_command("lb01_virtualization", "buy"),
        _buy_command("lb01_virtualization", "configure", {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2}),
        _buy_command("lb01_virtualization", "test"),
        _buy_command("lb01_virtualization", "deploy"),
    ]
    view3 = service.patch_sheet(1, 1, 3, 0, patch(commands))
    assert view3.revision == 1
    locked3 = service.lock(1, 1, 3, view3.revision).locked_revision
    service.advance(1, 1, 3, locked3)
    with Session(engine) as session:
        row = session.get(TransformationRoundV1, (1, 3))
        state = row.state["teams"]["1"]
        record = row.results["1"]["record"]
        entry = state["lab"]["lb01_virtualization"]
        assert entry["status"] == "deployed" and entry["deployed_round"] == 3
        assert entry["config"] == {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2}
        assert state["spend_lines"]["lab LB-01"] == pytest.approx(0.07)
        assert record["lab"][0]["status"] == "deployed" and record["lab"][0]["applied"] is False
        restored = team_from_json(team_to_json(team_from_json(state)))
        assert restored.lab == state["lab"]
    engine.dispose()
