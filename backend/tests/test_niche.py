"""W18B. The declared segment controls service evidence and replenishment."""

from copy import deepcopy

import pytest

from app.transformation import niche, specialist_workflows

READY = dict(active=1, rights=1, redesign=1, blocked=None)
STRATEGY = dict(price_policy=dict(min_margin=0.1))


def close(cash=1):
    rows = [
        dict(
            order_id=i,
            segment=key,
            ordered_milli=10000,
            reserved_milli=reserved,
            shipped_milli=shipped,
            returned_milli=damage,
            price_cents=price,
        )
        for i, (key, reserved, shipped, damage, price) in enumerate(
            [
                ("other", 0, 0, 0, 10000000),
                ("chosen", 4000, 3000, 100, 10000000),
                ("chosen", 8000, 8000, 0, 5100000),
                ("chosen", 10000, 10000, 0, 10000000),
            ]
        )
    ]
    return dict(
        payables=dict(sales=dict(rows=rows)),
        balance_sheet=dict(cash=cash),
        ops=dict(material_per_unit=0.05),
    )


def test_commitment_uses_only_declared_orders_and_profitable_stock_gap():
    previous = close()
    saved = deepcopy(previous)
    policy = niche.plan(previous, dict(READY, rights=0.5), "chosen", STRATEGY)
    assert previous == saved
    assert policy["target"] == "chosen"
    assert policy["sources"] == [1, 2]
    assert policy["shortage_milli"] == 9000
    assert policy["coverage"] == 0.5
    assert policy["buffer_milli"] == 3000
    assert policy["availability"] == pytest.approx(0.5 * 20900 / 30000)
    fresh = [dict(segment=k) for k in ("other", "chosen", "other", "other")]
    assert specialist_workflows.prioritize(fresh, {}, policy)[0] is fresh[1]


@pytest.mark.parametrize("cash,expected", [(-1, 0), (0, 0), (0.01254, 250), (1, 6000)])
def test_material_budget_is_bounded_by_cash_in_whole_milli_units(cash, expected):
    policy = niche.plan(close(cash), READY, "chosen", STRATEGY)
    assert type(policy["buffer_milli"]) is int
    assert policy["buffer_milli"] == expected


def test_missing_declaration_and_outage_disable_all_effects():
    for target, ready in [(None, READY), ("chosen", dict(READY, blocked="delayed"))]:
        policy = niche.plan(close(), ready, target, STRATEGY)
        assert policy["blocked"]
        assert policy["target"] == target
        assert (
            policy["availability"] == policy["coverage"] == policy["buffer_milli"] == 0
        )
        assert policy["sources"] == ([1, 2] if target else [])


def test_full_service_is_evidence_but_empty_order_book_is_not():
    previous = close()
    rows = previous["payables"]["sales"]["rows"]
    for count in (1, 0):
        rows[:] = rows[3:]
        policy = niche.plan(previous, READY, "chosen", STRATEGY)
        assert policy["availability"] == count
        assert (
            policy["coverage"]
            == policy["shortage_milli"]
            == policy["buffer_milli"]
            == 0
        )
        assert not policy["sources"]


def test_target_buyers_respond_to_prior_shortfalls_without_changing_other_segments():
    previous = close()
    policy = niche.plan(previous, dict(READY, rights=0.5), "chosen", STRATEGY)
    row = dict(attrs=dict(availability=0.8), price_factor=1.0)
    segment = dict(key="other", ideals=dict(availability=0.85))
    specialist_workflows.apply_terms(row, policy, [], segment, STRATEGY, {})
    assert "commitment" not in row
    segment["key"] = "chosen"
    specialist_workflows.apply_terms(row, policy, [], segment, STRATEGY, {})
    assert row["attrs"]["availability"] == pytest.approx(0.4 + 0.5 * 20900 / 30000)
    assert row["price_factor"] == 1.0
