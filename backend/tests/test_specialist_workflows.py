"""W17–18 pilots share a W16 opening and act only on closed orders."""

import json
from copy import deepcopy

import pytest

from app.transformation import (
    competition,
    fulfillment,
    operations,
    score_evidence,
    specialist_workflows as work,
)
from scripts.w18_trials import STACKS, decisions, opening

READY = dict(blocked=None, active=1, rights=1, redesign=1)


def test_inspection_uses_damaged_segments_and_trades_capacity_for_fewer_returns():
    rows = [
        dict(order_id=i, segment=segment, shipped_milli=1000, returned_milli=damage)
        for i, (segment, damage) in enumerate([("a", 1), ("a", 0), ("b", 0)])
    ]
    policy = work.inspection(rows, READY)
    assert policy["sources"] == [0]
    assert policy["coverage"] == pytest.approx(2 / 3)
    assert not work.inspection(rows[1:], READY)["coverage"]
    assert not work.inspection([], READY)["coverage"]

    def dispatch(specialist):
        return fulfillment.fulfill(
            "1",
            2,
            {"a": 600000},
            [],
            600000,
            100,
            True,
            value=dict(routing=0, learning=0, agreements={}, specialist=specialist),
        )

    baseline = dispatch(None)
    assert dispatch(work.inspection(rows, dict(READY, blocked="failed"))) == baseline
    checked = dispatch(policy)
    assert checked["shipped_milli"] == round(
        fulfillment.CONNECTED_LIMIT * (1 - 0.05 * 2 / 3)
    )
    assert checked["returned_milli"] == checked["shipped_milli"] // 1000
    assert checked["returned_milli"] < baseline["returned_milli"]


def test_reservation_breaks_affinity_ties_by_lost_sales_and_protects_renewals():
    rows = [
        dict(
            order_id=i,
            segment=segment,
            price_cents=price,
            ordered_milli=1000,
            shipped_milli=500,
        )
        for i, (segment, price) in enumerate([("a", 2), ("b", 3), ("c", 100)])
    ]
    affinity = dict(a=2, b=2, c=1)
    policy = work.reservation(rows, READY, affinity)
    assert policy["target"] == "b"
    assert policy["sources"] == [1]
    assert policy["shortage_milli"] == 500
    assert not work.reservation(rows[2:], READY, affinity)["coverage"]
    fresh = [dict(segment=s, order_id=i) for i, s in enumerate("aabab")]
    agreements = {"a": [dict(status="Renewed"), dict(status="Lost")]}
    ordered = work.prioritize(fresh, agreements, policy)
    assert [r["order_id"] for r in ordered] == [0, 2, 4, 1, 3]
    assert work.prioritize(fresh, agreements, dict(policy, coverage=0)) == fresh
    assert [r["order_id"] for r in fresh] == list(range(5))


def test_pilot_is_pinned_and_has_the_same_handover_as_w16():
    with pytest.raises(competition.DecisionError, match="require customer agreements"):
        operations.configure({}, None, specialists=True)
    pilot, state, history = json.loads(opening(*([True] * 7), specialists=True))
    old, prior, records = json.loads(opening(*([True] * 7)))
    assert history == records
    assert state[operations.SPECIALISTS] is True
    assert {k: v for k, v in state.items() if k != operations.SPECIALISTS} == prior
    for pack, saved in ((pilot, prior), (old, state)):
        with pytest.raises(competition.DecisionError, match="Specialist workflows"):
            competition.section_from_state(pack, saved, history)
    section = competition.section_from_state(old, prior, records)
    for row in competition.run_round(section, {}).values():
        assert "specialist" not in row["operating_value"]


def test_matched_specialists_resume_recover_and_reconcile(monkeypatch):
    monkeypatch.setitem(STACKS, "design", ("knowledge",))
    block, state, history = json.loads(opening(*([True] * 7), specialists=True))
    section = competition.section_from_state(block, state, history)
    cases = [
        ("design", 1, "full"),
        ("scm", 3, "full"),
        ("design", 1, "basic"),
        ("scm", 3, "basic"),
        ("design", 0, "full"),
        ("scm", 2, "full"),
    ]
    for t in range(1, 10):
        plans = {
            str(j): decisions(stack, i, t, case)
            for j, (stack, i, case) in enumerate(cases, 1)
        }
        if t == 7:
            saved = json.loads(
                json.dumps(
                    [
                        competition.section_to_state(section),
                        {firm.key: firm.records for firm in section.teams},
                    ]
                )
            )
            resumed = competition.section_from_state(block, *saved)
            outage = competition.run_round(
                deepcopy(section),
                plans,
                {
                    k: dict(receipt_conditions=dict(integration="failed"))
                    for k in ("1", "2")
                },
            )
            for key in ("1", "2"):
                policy = outage[key]["operating_value"]["specialist"]
                assert policy["blocked"] == "failed" and not policy["coverage"]
            expected = competition.run_round(section, plans)
            section = resumed
        rows = competition.run_round(section, plans)
        if t == 7:
            assert rows == expected
        policies = {k: r["operating_value"]["specialist"] for k, r in rows.items()}
        assert policies["5"] is policies["6"] is None
        for k in ("3", "4"):
            assert policies[k]["blocked"] and not policies[k]["coverage"]
        for firm in section.teams[:2]:
            policy = policies[firm.key]
            prior = firm.records[-2]["payables"]["sales"]["rows"]
            assert set(policy["sources"]) <= {r["order_id"] for r in prior}
            if t in (5, 7, 9):
                assert policy["sources"] and 0 < policy["coverage"] <= 1
                assert not policy["blocked"]
            if t == 8:
                assert policy["blocked"] == "delayed" and not policy["coverage"]
        for row in rows.values():
            assert abs(row["trial_balance_sum"]) < 1e-6
            assert all(
                abs(s["residual"]) < 1e-8
                for s in row["bridges"]["share"]["segments"].values()
            )
    for firm in section.teams[:2]:
        records = list(enumerate(firm.records, -3))
        score_evidence.audit(section, firm, records)
        firm.records[-1]["operating_value"]["specialist"]["sources"] = []
        with pytest.raises(ValueError, match="Specialist policy"):
            score_evidence.audit(section, firm, records)


def test_niche_reservations_preserve_order_dates_and_do_not_create_stock():
    def dispatch(policy):
        return fulfillment.fulfill(
            "1",
            3,
            {"a": 20000, "b": 20000},
            [],
            20000,
            100,
            True,
            value=dict(routing=0, learning=0, agreements={}, specialist=policy),
        )

    normal = dispatch(None)
    focus = dispatch(dict(product="scm_suite", coverage=1, target="b"))
    assert [r["order_id"] for r in normal["rows"]] == [
        r["order_id"] for r in focus["rows"]
    ]
    assert normal["shipped_milli"] == focus["shipped_milli"] == 20000
    assert [r["segment"] for r in focus["rows"] if r["shipped_milli"]] == ["b", "b"]
    assert [r["segment"] for r in focus["backlog"]] == ["a", "a"]
