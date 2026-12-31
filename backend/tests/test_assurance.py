"""Assurance requires inspected lots for the buyer and unused quality headroom."""

import pytest

from app.transformation.assurance import offer

POLICY = dict(product="knowledge", coverage=1, blocked=None)
BUYER = dict(key="a", weights=dict(quality=0.3), ideals=dict(quality=0.95))
STRATEGY = dict(price_policy=dict(quality_premium=0.1))


def closed(policy=POLICY, connected=True, returned=0, quality=0.4):
    sales = dict(
        connected=connected,
        shipped_milli=10000,
        returned_milli=returned,
        rows=[dict(segment="a", shipped_milli=10000, returned_milli=returned)],
    )
    return dict(
        operating_value=dict(specialist=policy),
        payables=dict(sales=sales),
        customer_attributes=dict(quality=quality),
    )


@pytest.mark.parametrize(
    "history, policy, buyer",
    [
        ([], POLICY, BUYER),
        ([closed(), closed(None)], POLICY, BUYER),
        ([closed(connected=False)], POLICY, BUYER),
        ([closed(dict(POLICY, coverage=0))], POLICY, BUYER),
        ([closed(dict(POLICY, product="scm_suite"))], POLICY, BUYER),
        ([closed(returned=10000)], POLICY, BUYER),
        ([closed()], dict(POLICY, blocked="delayed"), BUYER),
        ([closed()], dict(POLICY, product="scm_suite"), BUYER),
        ([closed()], POLICY, dict(BUYER, key="b")),
    ],
)
def test_no_assurance_without_matching_inspection(history, policy, buyer):
    assert offer(history, policy, buyer, STRATEGY) == dict(
        premium=0.0, quality=0.0, proof_milli=0
    )


def test_headroom_uses_same_two_quarters_as_base_price_and_buyer_preference():
    history = [closed(quality=0), closed(quality=0.8), closed()]
    result = offer(history, POLICY, BUYER, STRATEGY)
    assert result["quality"] == 0.95
    assert result["premium"] == pytest.approx(0.1 * (1 - 0.6) * 0.3 * 0.95)
    indifferent = dict(BUYER, weights=dict(quality=0))
    assert offer(history, POLICY, indifferent, STRATEGY)["premium"] == 0
    assert offer([closed(quality=1)], POLICY, BUYER, STRATEGY)["premium"] == 0


def test_returns_reduce_proof_and_current_capacity_limits_the_claim():
    history = [closed(dict(POLICY, coverage=0.5), returned=60)]
    prior = offer(history, POLICY, BUYER, STRATEGY)
    limited = offer(history, dict(POLICY, coverage=0.2), BUYER, STRATEGY)
    assert prior["proof_milli"] == limited["proof_milli"] == 4970
    assert prior["quality"] == pytest.approx(0.497 * 0.5 * 0.95)
    assert limited["quality"] == pytest.approx(0.2 * 0.5 * 0.95)
    assert 0 < limited["premium"] < prior["premium"]
    assert offer([closed(returned=100)], POLICY, BUYER, STRATEGY)["premium"] == 0


def test_partial_inspection_changes_only_covered_buyers_and_respects_case_ceiling():
    from app.transformation.specialist_workflows import apply_terms

    row = dict(attrs=dict(quality=0.4, price_value=0.5), price_factor=1.149)
    market = dict(price_factor_max=1.15, price_sensitivity=2.5)
    apply_terms(row, dict(POLICY, coverage=0.5), [closed()], BUYER, STRATEGY, market)
    assert row["attrs"]["quality"] == pytest.approx(0.675)
    assert row["price_factor"] == 1.15
    assert row["commitment"]["premium"] == pytest.approx(0.001)
    assert row["attrs"]["price_value"] == pytest.approx(0.125)
