"""W14H market preferences, gradual yield recovery and saved rules."""

import json

import pytest

from app.transformation import competition, operations
from scripts.w14_diagnostics import opening


def test_buyer_stops_rewarding_service_at_target():
    segment = dict(weights={"service": 1}, ideals={"service": 0.8})

    def utility(level, current=True):
        return competition.segment_utility(segment, {"service": level}, current)

    assert utility(0.6) < utility(0.8) == utility(1.0)
    assert utility(1.0, False) < utility(0.8, False)


@pytest.mark.parametrize("current", [False, True])
def test_rules_persist_and_cover_the_old_execution_threshold(current):
    block, state, records = json.loads(opening(True, True, current))
    section = competition.section_from_state(block, state, records)
    competition.run_round(section, {})
    state = competition.section_to_state(section)
    records = {firm.key: firm.records for firm in section.teams}
    wrong = block.copy()
    if current:
        del wrong[operations.OPERATING_RETURNS]
    else:
        wrong[operations.OPERATING_RETURNS] = True
    with pytest.raises(competition.DecisionError, match="Operating returns"):
        competition.section_from_state(wrong, state, records)
    section = competition.section_from_state(block, state, records)
    levels = dict(zip(("1", "2", "3", "4"), (0, 0.1499, 0.15, 1)))
    results = competition.run_round(
        section,
        {},
        {
            key: {"derived_caps": {"production_execution": level}}
            for key, level in levels.items()
        },
    )
    for key, level in levels.items():
        r = results[key]
        assert r["capabilities"].get("production_execution", 0) == level
        loss = 0.003 * (1 - level if current else float(level < 0.15))
        assert r["kpis"]["yield"] == pytest.approx(0.88 + 0.08 * 0.45 * level - loss)
        experience = r["operating_value"]["experience"]
        service = 2 * (experience - 0.5) if current else 0.3 + 0.6 * (experience - 0.8)
        assert r["customer_attributes"]["service"] == pytest.approx(
            max(0, min(1, service))
        )


def test_inherited_year_including_first_score_bridge_is_identical():
    _, original, old_records = json.loads(opening(True, True, False))
    _, revised, new_records = json.loads(opening(True, True, True))
    assert revised.pop(operations.OPERATING_RETURNS) is True
    assert original == revised
    assert old_records == new_records
