from copy import deepcopy
import json
from types import SimpleNamespace

import pytest

from app.simulation.content import load_runtime_pack
from app.transformation import operations, single_market
from app.transformation.catalogue import student_catalogue
from app.transformation.competition import (
    new_section,
    run_round,
    section_to_state,
    section_from_state,
)
from app.transformation.competition_present import build_competition_view
from scripts.e6_calibration import PACK, STRATEGIES
from scripts.single_market_review import trial


@pytest.fixture(scope="module")
def content():
    return student_catalogue(load_runtime_pack(PACK))


def test_single_plant_resizing_is_local_and_idempotent(content):
    block = content["competition"]
    original = deepcopy(block)
    for count in (0, 2, 6, 10):
        assert single_market.calibrate(block, count) is block
    solo = single_market.calibrate(block, 1)
    assert single_market.calibrate(solo, 1) == solo
    total = sum(s["base_units"] for s in block["segments"])
    target = block["constants"]["plant"]["capacity0"]
    assert sum(s["base_units"] for s in solo["segments"]) == pytest.approx(target)
    for row, baseline in zip(solo["segments"], block["segments"], strict=True):
        assert row["base_units"] / target == pytest.approx(
            baseline["base_units"] / total
        )
    solo["constants"]["plant"]["capacity0"] = 0
    solo["segments"][0]["weights"].clear()
    assert block == original


def test_legacy_solo_and_multiplayer_unchanged(content):
    specs = [dict(key=str(i), name=f"Firm {i}") for i in range(1, 4)]
    for profile, count in (
        (operations.MEASURED_PROFILE, 1),
        (operations.CONTROL_PROFILE, 3),
    ):
        pack = operations.configure(content, profile)["competition"]
        original = deepcopy(pack)
        s = new_section(pack, specs[:count])
        assert s.pack == original
        assert sum(s.prev_potential.values()) == pytest.approx(1374)
        state = json.loads(json.dumps(section_to_state(s)))
        restored = section_from_state(pack, state)
        assert restored.pack == original == pack


def test_generic_strategy_openings_stay_close_to_named_profile_share(content):
    pack = operations.configure(content, operations.CONTROL_PROFILE)["competition"]
    for strategy in STRATEGIES:
        section = new_section(
            pack, [dict(key="1", name="Generic firm", strategy=strategy)]
        )
        assert abs(section.teams[0].start_share - 0.60) < 0.02
        again = section_from_state(
            section.pack, json.loads(json.dumps(section_to_state(section)))
        )
        assert again.pack == section.pack


@pytest.mark.parametrize(
    "name", ["Ampfield Energy", "Northstar Cell Works", "Generic firm"]
)
def test_solo_routes_and_midcourse_restore(content, name):
    pack = operations.configure(content, operations.CONTROL_PROFILE)["competition"]
    before = deepcopy(pack)
    manual = list(trial(pack, name, "manual"))
    auto = list(trial(pack, name, "auto"))
    assert pack == before
    assert len(auto) == len(manual) == 10
    assert auto[0]["market"] == pytest.approx(420)
    assert 0.55 < auto[0]["opening_share"] < 0.65
    assert all(r["on_time"] > 0 for r in auto[3:] + manual[3:])
    assert sum(r["on_time"] for r in auto[3:]) > sum(r["on_time"] for r in manual[3:])


def test_student_segments_match_opening_and_restored_market(content):
    configured = operations.configure(content, operations.CONTROL_PROFILE)
    firm = SimpleNamespace(id=1, name="Ampfield Energy")
    section = new_section(configured["competition"], [dict(key="1", name=firm.name)])
    rows = []
    for t in (1, 2):
        view = build_competition_view(
            configured,
            teams=[firm],
            current_team=firm,
            rows=rows,
            prior=rows[-1] if rows else None,
            round_number=t,
            commands=[],
            strategies_by_id={1: "cost_leadership"},
            strategy_labels={},
            pending_strategy="",
            pending_objectives=None,
        )
        assert sum(s["base_units"] for s in view["segments"]) == pytest.approx(420)
        assert sum(
            view["baseline"]["start_demand_by_segment"].values()
        ) == pytest.approx(252)
        assert view["kpi_names"]["ap_match"] == "Invoice processing and controls"
        from app.transformation.company import build_baseline

        inherited = build_baseline(
            configured,
            company=firm.name,
            strategy="Cost leadership",
            strategy_key="cost_leadership",
            unit_labels={},
            opening=view["baseline"],
        )
        for group in ("strategy_kpis", "kpis"):
            k15 = next(x for x in inherited[group] if x["key"] == "K15_ap_match")
            assert k15["value"] == f"{view['baseline']['kpis']['ap_match']:.1%}"
        assert inherited["scorecard"]["index"] == view["baseline"]["firm_score"]
        if not rows:
            record = run_round(section, {})["1"]
            rows.append(
                SimpleNamespace(
                    round=1,
                    results={"1": {"record": record}},
                    state={"competition": section_to_state(section)},
                )
            )
        else:
            assert view["score_evidence"]["firm_score"] == pytest.approx(
                record["firm_score"]
            )
