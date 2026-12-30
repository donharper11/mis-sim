"""W14D commercial evidence, timing and compatibility."""

from copy import deepcopy
import json

import pytest

from app.transformation import (
    competition as engine,
    market_evidence as market,
    score_evidence,
)
from scripts.w14_diagnostics import opening, plan
from test_ap_migration import reload


def evidence(kept=1000, returned=0, offset=0, service=0, innovation=0.15, fit=1.0):
    sales = dict(
        opening_milli=0,
        ordered_milli=1000,
        shipped_milli=kept,
        returned_milli=returned,
        rows=[
            dict(
                origin=0,
                segment="volume_oem",
                ordered_milli=1000,
                shipped_milli=kept,
                returned_milli=returned,
            )
        ],
    )
    record = dict(
        round=0,
        payables=dict(sales=sales),
        kpis=dict(on_time=0.6),
        capabilities=dict(service_case_mgmt=service),
        segment_offers=dict(volume_oem=dict(price_offset=offset)),
        customer_attributes=dict(innovation=innovation, service=0.3, quality=0.42),
    )
    policy = dict(
        quality_premium=0.1,
        service_premium=0.08,
        innovation_premium=0.05,
        pass_through=0.65,
    )
    strategy = dict(
        segment_affinity=dict(volume_oem=fit, innovation_ev=0.5), price_policy=policy
    )
    return market.evidence([record], strategy, dict(units=1, floor=0.9))


def test_performance_and_pricing():
    high = evidence()
    assert high["affinity"]["volume_oem"] > evidence(kept=600)["affinity"]["volume_oem"]
    for change in (dict(returned=10), dict(service=1), dict(innovation=0.4)):
        other = evidence(**change)
        if "returned" in change:
            assert other["premium"] < high["premium"]
        else:
            assert other["premium"] > high["premium"]
    assert high["delivery"]["innovation_ev"] is None
    assert high["discount"] == pytest.approx(0.065)
    assert evidence(offset=-0.06)["discount"] == pytest.approx(0.005)
    assert evidence(offset=-0.08)["discount"] == 0
    assert evidence(kept=0)["damage"] is None


def test_history_replay_and_audit():
    block, state, h = json.loads(opening(market_rules=True))
    section = engine.section_from_state(block, state, h)
    bad = block.copy()
    del bad[market.SETTING]
    with pytest.raises(engine.DecisionError, match="Market rules"):
        engine.section_from_state(bad, state, h)
    records = deepcopy(h)
    for t in range(1, 4):
        result = engine.run_round(
            section, {f.key: plan("diff_innovation", t) for f in section.teams}
        )
        for key, r in result.items():
            assert r["market_evidence"] == market.evidence(
                records[key][-2:],
                block["strategies"]["differentiation"],
                r["economics"],
            )
            records[key].append(r)
        section = reload(section)
    team = section.teams[0]
    history = list(enumerate(team.records, -3))
    report = score_evidence.audit(section, team, history)
    item = next(r for r in report["rows"] if r["key"] == "op_margin")
    assert item["market"]["strategy"] == "Differentiation"
    assert len(item["market"]["segments"]) == 4
    for field in ["premium", "discount", "service"]:
        history[-1][1]["market_evidence"][field] += 0.01
        with pytest.raises(ValueError, match="Commercial evidence"):
            score_evidence.audit(section, team, history)
        history[-1][1]["market_evidence"][field] -= 0.01


def test_prior_sections_keep_original_rules(monkeypatch):
    monkeypatch.setenv("W14_WORKLOAD_HOSTS", "1")
    monkeypatch.setenv("W14_TRAINED_USE", "1")
    opening.cache_clear()
    block, state, h = json.loads(opening())
    old = engine.section_from_state(block, state, h)
    report = engine.run_round(old, {})
    assert all("market_evidence" not in r for r in report.values())
    opening.cache_clear()
