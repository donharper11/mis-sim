import json

import pytest
from pydantic import ValidationError

from app.simulation.types import CommandV1
from app.transformation import competition
from scripts.w22_review import opening


CL = dict(financial=40, customer=15, internal=30, learning=15)
CI = dict(financial=20, customer=40, internal=20, learning=20)


@pytest.mark.parametrize("bad", [
    dict(CL, financial=41, customer=14), dict(CL, customer=9, learning=21),
    {}, dict(CL, financial=39), dict(CL, financial=40.0),
    dict(CL, financial=-1, customer=56), dict(CL, extra=0),
    dict(CL, financial=True, customer=54),
])
def test_require_whole_percentages(bad):
    with pytest.raises(ValidationError):
        CommandV1(key="card", op="model_bsc", weights=bad)


def test_team_weights_survive_reload_and_lock_without_changing_prior_scores():
    section = competition.section_from_state(*json.loads(opening(*([True] * 13))))
    competition.validate_team_round(section.pack, section.teams[0], 1, [
        {"bsc": dict(CL, customer=10, learning=20)}
    ])
    with pytest.raises(competition.DecisionError, match="10% to 40%"):
        competition.validate_team_round(section.pack, section.teams[0], 1, [
            {"bsc": dict(CL, financial=41, customer=14)}
        ])
    with pytest.raises(competition.DecisionError, match="one scorecard"):
        competition.validate_team_round(section.pack, section.teams[0], 1, [{"bsc": CL}, {"bsc": CI}])
    competition.run_round(section, {"1": [{"bsc": CL}]})
    competition.run_round(section, {"1": [{"bsc": CI}]})
    section = competition.section_from_state(
        section.pack, competition.section_to_state(section),
        {f.key: f.records for f in section.teams},
    )
    for team in section.teams[:2]:
        with pytest.raises(competition.DecisionError, match="locked"):
            competition.validate_team_round(section.pack, team, 3, [{"bsc": CL}])
    competition.run_round(section, {})
    first, second = section.teams[:2]
    for r, weights in zip(first.records[-3:], [CL, CI, CI], strict=True):
        assert r["company_scorecard"]["weights"] == {k: v / 100 for k, v in weights.items()}
        assert "perspective_weights" not in r
        assert r["firm_score"] == pytest.approx(sum(r["perspectives"].values()) / 4)
        assert r["company_scorecard"]["score"] == pytest.approx(sum(
            r["perspectives"][k] * v / 100 for k, v in weights.items()
        ))
        assert r["bridges"]["score"]["check"] < 1e-10
        assert "weight_effect" not in r["bridges"]["score"]
    assert first.records[-1]["cumulative_score"] == pytest.approx(
        sum(sum(r["perspectives"].values()) / 4 for r in first.records[-3:]) / 3
    )
    assert not second.bsc
    for r in second.records[-3:]:
        assert r["firm_score"] == pytest.approx(sum(r["perspectives"].values()) / 4)
