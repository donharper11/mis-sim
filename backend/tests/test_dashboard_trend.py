"""Dashboard multi-firm trend payload for the 0.9 competition view."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from app.simulation.content import load_runtime_pack
from app.transformation.competition import new_section, run_round, section_to_state
from app.transformation.competition_present import build_competition_view

PACK = Path(__file__).resolve().parents[1] / "packs" / "quellis_transformation_090"


def _view_after_two_rounds():
    content = load_runtime_pack(PACK).transformation
    block = content["competition"]
    section = new_section(block, [
        {"key": "1", "name": "Alpha Cells", "strategy": "cost_leadership", "objectives": []},
        {"key": "2", "name": "Beta Power", "strategy": "differentiation", "objectives": []},
    ])
    rows = []
    for round_number in (1, 2):
        records = run_round(section, {"1": [], "2": []})
        rows.append(SimpleNamespace(
            round=round_number,
            results={key: {"decisions": [], "record": record} for key, record in records.items()},
            state={"competition": section_to_state(section)},
        ))
    teams = [
        SimpleNamespace(id=1, name="Alpha Cells"),
        SimpleNamespace(id=2, name="Beta Power"),
    ]
    view = build_competition_view(
        content,
        teams=teams,
        current_team=teams[0],
        rows=rows,
        prior=rows[-1],
        round_number=3,
        commands=[],
        strategies_by_id={1: "cost_leadership", 2: "differentiation"},
        strategy_labels={1: "Cost Leadership", 2: "Differentiation"},
        pending_strategy="",
        pending_objectives=None,
    )
    return view, rows, section


def test_dashboard_trend_includes_every_team_and_round_with_opening_point():
    view, rows, _ = _view_after_two_rounds()
    assert view["closed_rounds"] == [1, 2]
    score_trend = view["score_trend"]
    assert len(score_trend) == 2
    assert {row["name"] for row in score_trend} == {"Alpha Cells", "Beta Power"}
    assert sum(1 for row in score_trend if row["is_current_team"]) == 1
    for entry in score_trend:
        points = entry["points"]
        assert [point["round"] for point in points] == [0, 1, 2]
        assert all(isinstance(point["firm_score"], (int, float)) for point in points)
        latest = rows[-1].results[entry["key"]]["record"]
        assert points[-1]["firm_score"] == latest["firm_score"]
        assert points[-1]["rank"] == latest["rank"]
    # Opening positions are preserved at round 0, so the chart starts before round 1 closes.
    assert score_trend[0]["points"][0]["firm_score"] != score_trend[1]["points"][0]["firm_score"]


def test_dashboard_share_trend_includes_incumbents_and_sums_to_closed_pool():
    view, _, _ = _view_after_two_rounds()
    share_trend = view["share_trend"]
    assert len(share_trend) == 4  # two teams plus two incumbents
    assert sum(1 for row in share_trend if row["kind"] == "incumbent") == 2
    for entry in share_trend:
        assert [point["round"] for point in entry["points"]] == [0, 1, 2]
        assert all(0 <= point["share"] <= 1 for point in entry["points"])
    for index in range(3):
        assert abs(sum(entry["points"][index]["share"] for entry in share_trend) - 1.0) < 1e-6


def test_dashboard_trend_handles_open_round_one_with_opening_points_only():
    content = load_runtime_pack(PACK).transformation
    block = content["competition"]
    section = new_section(block, [
        {"key": "1", "name": "Alpha Cells", "strategy": "cost_leadership", "objectives": []},
        {"key": "2", "name": "Beta Power", "strategy": "differentiation", "objectives": []},
    ])
    teams = [SimpleNamespace(id=1, name="Alpha Cells"), SimpleNamespace(id=2, name="Beta Power")]
    view = build_competition_view(
        content, teams=teams, current_team=teams[0], rows=[], prior=None, round_number=1,
        commands=[], strategies_by_id={1: "cost_leadership", 2: "differentiation"},
        strategy_labels={1: "Cost Leadership", 2: "Differentiation"},
        pending_strategy="", pending_objectives=None,
    )
    assert view["closed_rounds"] == []
    assert all(len(row["points"]) == 1 and row["points"][0]["round"] == 0 for row in view["score_trend"])
    assert all(len(row["points"]) == 1 for row in view["share_trend"])
    assert len(section.teams) == 2
