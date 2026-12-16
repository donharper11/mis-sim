"""Pack-level calibration settings and target checks for the 10-round model."""

from __future__ import annotations

from pathlib import Path

from app.transformation.calibrate import check_calibration, format_report
from app.transformation.model import load_content, new_team

PACK = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation"


def test_pack_calibration_targets_are_met():
    content = load_content(PACK)
    report = check_calibration(content)
    assert report["passed"], [item for item in report["checks"] if not item["passed"]]
    assert len(report["checks"]) >= 15
    assert "CALIBRATION TARGETS MET" in format_report(report)
    # Demo sections have two teams; the model still starts each one level.
    demo = report["results"]["N=2 demo"]
    assert [row["script"] for row in demo] == ["competent", "median"]
    assert all(0 < row["firm_score"] < 1 for row in demo)


def test_calibration_settings_are_read_from_the_pack():
    content = load_content(PACK)
    report = check_calibration(content)
    settings = report["settings"]
    assert settings["budget_per_round"] == content["budget_per_round"]
    assert settings["market"]["team_base_mwh"] == content["market"]["team_base_mwh"]
    assert settings["data_errors"] == content["data"]["entities"]
    assert settings["perspective_weights"] == content["scoring"]["perspectives"]
    # The opening order uses the pack's opening yield, not an engine literal.
    changed = {**content, "kpis": {**content["kpis"], "rules": {
        **content["kpis"]["rules"],
        "K11_yield": {**content["kpis"]["rules"]["K11_yield"], "base": 0.80},
    }}}
    team = new_team(changed, "test")
    assert team.last_order == changed["market"]["team_base_mwh"] / 0.80
