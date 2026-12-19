"""C16-9: 0.8.0 calibration review — neutral parity and an active-feature 10-round scenario."""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from app.transformation.calibrate import MIXES, check_calibration
from app.transformation.model import load_content, new_section, run_round, run_scripts

ROOT = Path(__file__).resolve().parents[2]
PACK_070 = ROOT / "backend" / "packs" / "quellis_transformation"
PACK_080 = ROOT / "backend" / "packs" / "quellis_transformation_080"


def _buy(key: str) -> dict:
    return {"buy": key, "rollout": "basic", "train": 1.0, "licences": 1.0, "cutover": "bigbang"}


def _lab(module: str, action: str, config: dict | None = None) -> dict:
    item = {"module": module, "action": action}
    if config is not None:
        item["config"] = config
    return {"lab": item}


ACTIVE_ROUNDS = {
    1: [
        {"objectives": ["innovation", "operational_excellence"]},
        {"governance": {"ownership": "assigned", "access": "role_based", "quality_gate": "validation", "retention": "statutory", "audit_cadence": "sample"}},
        {"request_response": {"request": "stock_count_mismatch", "choice": "recount_tonight", "note": "Count tonight."}},
        {"challenge_response": {"challenge": "privacy_cameras_line2", "choice": "privacy_first", "note": "Consult first."}},
        {"program": "decision_rights_workshop", "target": "operations"},
        _buy("hybrid_plat"), _buy("edge_kit"), _buy("edi"), _buy("integration"),
    ],
    2: [
        {"supply_chain": {"signal_sharing": "collaborative"}},
        {"challenge_response": {"challenge": "ai_hiring_screening", "choice": "audit_and_human_review"}},
        _lab("lb04_quantum", "buy"),
        _lab("lb04_quantum", "configure", {"service": "braket", "qubits": 6, "steps": 8, "shots": 100}),
        _lab("lb04_quantum", "test"),
        _lab("lb04_quantum", "deploy"),
    ],
    3: [
        {"challenge_response": {"challenge": "customer_meter_data", "choice": "opt_in_consent"}},
        {"challenge_response": {"challenge": "open_source_licence", "choice": "open_source_module"}},
        _lab("lb01_virtualization", "buy"),
        _lab("lb01_virtualization", "configure", {"os": "ubuntu", "ha": True, "workloads": 2, "hosts": 2}),
        _lab("lb01_virtualization", "test"),
        _lab("lb01_virtualization", "deploy"),
        _lab("lb02_edge_box", "buy"),
        _lab("lb02_edge_box", "configure", {"sensors": 2, "processing": "edge", "data_mode": "alerts", "threshold": 84}),
        _lab("lb02_edge_box", "test"),
        _lab("lb02_edge_box", "deploy"),
    ],
    4: [
        {"challenge_response": {"challenge": "firmware_release_quality", "choice": "delay_and_test"}},
        _lab("lb03_edge_vision", "buy"),
        _lab("lb03_edge_vision", "configure", {"model_size": "medium", "hardware": "npu", "threshold": 50, "labeled_images": 2000, "retrained": True}),
        _lab("lb03_edge_vision", "test"),
        _lab("lb03_edge_vision", "deploy"),
    ],
    5: [
        {"challenge_response": {"challenge": "productivity_monitoring", "choice": "outcome_goals"}},
        {"program": "industry_standards_group"},
    ],
    6: [{"challenge_response": {"challenge": "ewaste_disposal", "choice": "certified_recycler"}}],
    7: [
        {"challenge_response": {"challenge": "smart_meter_digital_exclusion", "choice": "assisted_channel"}},
        {"challenge_response": {"challenge": "supplier_data_reuse", "choice": "anonymised_sharing"}},
    ],
    8: [{"challenge_response": {"challenge": "autonomous_scheduler", "choice": "human_approval_audit"}}],
    9: [
        {"challenge_response": {"challenge": "automation_job_displacement", "choice": "retrain_all"}},
        {"challenge_response": {"challenge": "battery_scrap_recycling", "choice": "closed_loop"}},
    ],
    10: [{"challenge_response": {"challenge": "audit_findings_disclosure", "choice": "full_disclosure"}}],
}


def test_080_neutral_calibration_matches_070_exactly():
    old, new = load_content(PACK_070), load_content(PACK_080)
    report_old, report_new = check_calibration(old), check_calibration(new)
    assert report_new["passed"] and len(report_new["checks"]) == 21
    assert report_new["results"] == report_old["results"]
    assert report_old["passed"]
    # Every neutral calibration mix produces the same revenue, operating profit, score and rows.
    for mix, scripts in MIXES.items():
        left = run_scripts(old, scripts).teams
        right = run_scripts(new, scripts).teams
        for a, b in zip(left, right):
            assert b.rows == a.rows
            for key in ("rev", "gm", "op", "spend", "budget_left", "inv", "fill"):
                assert math.isclose(getattr(b, key), getattr(a, key), rel_tol=1e-12, abs_tol=1e-12), (mix, key)
            assert len(b.kpi_hist) == 10
            for rk, nk in zip(a.kpi_hist, b.kpi_hist):
                for key in ("firm_score", "revenue", "operating_profit", "K11_yield", "K18_uptime", "K6_churn", "NPS", "DQ_index"):
                    assert math.isclose(float(nk[key]), float(rk[key]), rel_tol=1e-12, abs_tol=1e-12), (mix, key)
    teams = run_scripts(new, ["competent", "median", "negligent"]).teams
    assert [round(team.kpi_hist[-1]["firm_score"] * 100, 1) for team in teams] == [81.7, 49.6, 24.8]
    assert [round(team.kpi_hist[-1]["firm_score"], 4) for team in teams] == [0.8173, 0.4958, 0.2483]


@pytest.mark.parametrize("expected_score", [0.39557993013671877])
def test_080_active_feature_playthrough_is_bounded_and_exercises_all_layers(expected_score):
    content = load_content(PACK_080)
    section = new_section(content, ["active080"])
    records = []
    for t in range(1, 11):
        record = run_round(section, t, [ACTIVE_ROUNDS.get(t, [])])[0]
        records.append(record)
        assert section.teams[0].budget_left >= -1e-9, f"over budget in round {t}"
        assert 0.0 < float(record["firm_score"]) < 1.0
        assert all(math.isfinite(float(record[key])) for key in ("revenue", "operating_profit", "K11_yield", "K18_uptime", "K6_churn", "NPS"))
        assert "K23_bullwhip" in record and "bullwhip" in record
        assert "governance_policy" in record and record.get("audit_report")
    first = records[0]
    assert first["challenges"][0]["id"] == "privacy_cameras_line2"
    assert first["request_responses"][0]["request"] == "stock_count_mismatch"
    assert first["programs"] and first["programs"][0]["code"] == "PB-02"
    assert records[1]["lab"] and any(row["code"] == "LB-04" and row["status"] == "deployed" for row in records[1]["lab"])
    assert any(row["code"] == "LB-01" and row["applied"] for row in records[3]["lab"])
    assert any(row["code"] == "LB-02" and row["applied"] for row in records[3]["lab"])
    assert any(row["code"] == "LB-03" and row["applied"] for row in records[4]["lab"])
    assert records[1]["why"]["K23_bullwhip"]["value"] > 0
    team = section.teams[0]
    assert len(team.kpi_hist) == 10
    assert len(team.audit_history) == 10
    assert team.governance["audit_cadence"] == "sample"
    assert team.supply_chain_policy == "collaborative"
    assert len(team.challenge_responses) == 13
    assert {key: value["status"] for key, value in team.lab.items()} == {
        "lb04_quantum": "deployed", "lb01_virtualization": "deployed",
        "lb02_edge_box": "deployed", "lb03_edge_vision": "deployed",
    }
    assert len(team.programs) == 2
    assert team.kpi_hist[-1]["firm_score"] == pytest.approx(expected_score, rel=1e-12)
    assert team.rev == pytest.approx(134.23883016057798, rel=1e-12)
    assert team.op == pytest.approx(1.49742516360827, rel=1e-12)
    assert team.spend == pytest.approx(4.1098, rel=1e-9)
    assert team.spend_lines["governance"] == pytest.approx(1.2)
    assert team.spend_lines["program PB-02"] == pytest.approx(0.03)
    assert team.spend_lines["program PB-08"] == pytest.approx(0.05)
    assert team.spend_lines["lab LB-03"] == pytest.approx(0.031)
