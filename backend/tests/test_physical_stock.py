"""Quantity, material cost, and single-posting controls for the warehouse."""

from types import SimpleNamespace

import pytest

from app.transformation import ap_finance
from app.transformation.invoice_register import SCALE
from app.transformation.ledger import Ledger
from app.transformation.physical_stock import check_ledger, initial, move


def _move(opening, **changes):
    inputs = dict(
        period=1,
        received_milli=0,
        recorded_receipts_milli=0,
        received_cents=0,
        issued_milli=0,
        produced_milli=0,
        sold_milli=0,
        counted=False,
    )
    return move(opening, **(inputs | changes))


def test_short_delivery_and_later_count():
    opening = initial()
    stock, variance, issued, cogs = _move(
        opening,
        received_milli=980000,
        recorded_receipts_milli=1000000,
        received_cents=1960000,
        issued_milli=700000,
        produced_milli=700000,
    )
    assert opening == initial()
    assert (variance, issued, cogs) == (None, 1400000, 0)
    assert stock == dict(
        raw_milli=280000,
        recorded_milli=300000,
        raw_cents=560000,
        finished_milli=700000,
        finished_cents=1400000,
        last_count=None,
    )
    # A planner can request 290 but the warehouse is short ten.
    with pytest.raises(ValueError, match="Insufficient"):
        _move(stock, period=2, issued_milli=290000, produced_milli=290000)
    corrected, variance, issued, cogs = _move(stock, period=2, counted=True)
    assert (variance, issued, cogs) == (-20000, 0, 0)
    assert corrected == dict(stock, recorded_milli=280000, last_count=2)
    assert stock["recorded_milli"] == 300000
    assert _move(corrected, period=3) == (corrected, None, 0, 0)
    assert _move(corrected, period=3, counted=True)[1] == 0


def test_recorded_shortage_does_not_prevent_issue():
    stock, variance, _, _ = _move(
        initial(), received_milli=10, issued_milli=10, produced_milli=10
    )
    assert stock["recorded_milli"] == -10 and variance is None
    corrected, variance, _, _ = _move(stock, period=2, counted=True)
    assert corrected["recorded_milli"] == 0 and variance == 10


def test_two_weighted_averages_and_yield():
    stock = dict(
        initial(),
        raw_milli=100,
        recorded_milli=100,
        raw_cents=100,
        finished_milli=160,
        finished_cents=800,
    )
    closing, _, issued, cogs = _move(
        stock,
        received_milli=300,
        recorded_receipts_milli=300,
        received_cents=900,
        issued_milli=200,
        produced_milli=165,
        sold_milli=100,
    )
    # Raw 1000 cents / 400 milli, finished 1300 cents / 325 milli.
    assert (issued, cogs) == (500, 400)
    assert closing == dict(
        initial(),
        raw_milli=200,
        recorded_milli=200,
        raw_cents=500,
        finished_milli=225,
        finished_cents=900,
    )


def test_round_once_and_release_all_residual_cents():
    stock, _, issued, cogs = _move(
        initial(),
        received_milli=4,
        recorded_receipts_milli=4,
        received_cents=5,
        issued_milli=2,
        produced_milli=2,
        sold_milli=1,
    )
    assert (issued, cogs) == (3, 2)
    assert (stock["raw_cents"], stock["finished_cents"]) == (2, 1)
    assert _move(stock, period=2, issued_milli=2, produced_milli=2, sold_milli=3) == (
        initial(),
        None,
        2,
        3,
    )


@pytest.mark.parametrize(
    "invalid",
    [
        dict(period=0),
        dict(period=True),
        dict(unit="pack"),
        dict(counted=1),
        dict(received_milli=1.5),
        dict(received_milli=-1),
        dict(recorded_receipts_milli=-1),
        dict(received_cents=True),
        dict(received_cents=1),
        dict(issued_milli=-1),
        dict(produced_milli=-1),
        dict(sold_milli=-1),
        dict(sold_milli=1),
        dict(produced_milli=1),
        dict(received_milli=1, issued_milli=1),
    ],
)
def test_reject_invalid_movements(invalid):
    with pytest.raises(ValueError):
        _move(initial(), **invalid)


@pytest.mark.parametrize(
    "invalid",
    [
        dict(raw_milli=-1),
        dict(recorded_milli=False),
        dict(raw_cents=1),
        dict(finished_cents=-1),
        dict(finished_milli=0.5),
        dict(last_count=1),
        dict(last_count=2),
        dict(extra=1),
    ],
)
def test_reject_invalid_opening(invalid):
    with pytest.raises(ValueError):
        _move(dict(initial(), **invalid))


def _post(firm, received, sold):
    ap_finance._post(firm.ledger, 1, received, received, 0, 0)
    firm.ledger.post(
        1,
        "Cost of goods sold",
        [("materials_cogs", sold / SCALE), ("inventory", -sold / SCALE)],
        "noncash",
        "cogs",
    )


def test_ledger_reconciles_receipt_and_sale_once():
    firm = SimpleNamespace(ledger=Ledger())
    _post(firm, 1960000, 400000)
    stock = dict(
        initial(),
        raw_milli=280000,
        raw_cents=560000,
        finished_milli=500000,
        finished_cents=1000000,
    )
    check_ledger(firm, 1, stock, 1960000, 400000)
    check_ledger(firm, 2, stock, 0, 0)
    with pytest.raises(ValueError, match="Inventory"):
        check_ledger(firm, 1, dict(stock, raw_cents=559999), 1960000, 400000)
    # A balanced duplicate still conceals twice the turnover.
    _post(firm, 400000, 400000)
    with pytest.raises(ValueError, match="Duplicate"):
        check_ledger(firm, 1, stock, 1960000, 400000)


@pytest.mark.parametrize("category", ["production", "cogs"])
def test_duplicate_or_missing_journal_is_detected_even_when_balances_match(category):
    firm = SimpleNamespace(ledger=Ledger())
    _post(firm, 100, 100)
    journal = firm.ledger.entries
    entry = next(e for e in journal if e["category"] == category)
    journal.append(entry)
    with pytest.raises(ValueError, match="Duplicate"):
        check_ledger(firm, 1, initial(), 100, 100)
    journal.pop()
    journal.remove(entry)
    with pytest.raises(ValueError, match="Missing"):
        check_ledger(firm, 1, initial(), 100, 100)
