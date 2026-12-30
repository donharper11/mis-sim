"""Guard W14C isolation, matched endpoints and effect attribution."""

import io
from contextlib import ExitStack

import pytest

from scripts.w14c_strategy import decisions, engine, interventions, plan
from scripts.w14c_summary import attribution, summarize


def test_endpoints_and_portfolios():
    for t in range(1, 11):
        for mask, case in [(0, "base"), (7, "diff_innovation")]:
            assert decisions("standard", mask, t) == plan(case, t)
            assert (
                not decisions("hold", mask, t)
                if t > 1
                else all(
                    set(a) <= {"strategy", "objectives"}
                    for a in decisions("hold", mask, t)
                )
            )
        if t > 1:
            assert decisions("supply", 0, t) == decisions("supply", 7, t)
    assert decisions("supply", 7, 6)[0]["implementation"]["module"] == "inventory"


def test_interactions():
    # Equal shares of a joint effect, with independent main effects.
    values = {
        i: 10
        + bool(i & 1) * 2
        + bool(i & 2) * 3
        + bool(i & 4) * 4
        + 6 * (i == 7)
        + 4 * (i & 3 == 3)
        for i in range(8)
    }
    assert attribution(values) == pytest.approx(
        dict(pricing=6, affinity=7, alignment=6)
    )
    with pytest.raises(ValueError):
        attribution({0: 0, 7: 1})


def test_market_sensitivities_are_temporary():
    utility = engine.segment_utility
    seg = dict(weights={"price_value": 1}, ideals={"price_value": 0.6})
    attrs = dict(price_value=0.8)
    with ExitStack() as stack:
        interventions(stack, "price_saturation", {})
        assert engine.segment_utility(seg, attrs) == 1
        assert attrs == {"price_value": 0.8}
    assert engine.segment_utility is utility
    assert utility(seg, attrs) == pytest.approx(0.8)
    for case, target in [("breakeven", 0), ("margin_5", 0.05)]:
        block = dict(strategies={"a": dict(price_policy=dict(min_margin=0.02))})
        with ExitStack() as stack:
            interventions(stack, case, block)
            assert block["strategies"]["a"]["price_policy"]["min_margin"] == target


def test_reject_partial_or_duplicate_observations():
    header = "scenario,mask,company,round,score,cpi\n"
    row = "standard,0,Example,1,50,50\n"
    for count, match in [(1, "all ten rounds"), (2, "Duplicate")]:
        with pytest.raises(ValueError, match=match):
            list(summarize(io.StringIO(header + row * count)))
