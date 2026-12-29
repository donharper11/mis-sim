"""Cash collection is independent of shipment, invoicing and return credits."""

from copy import deepcopy
import json

import pytest

from app.transformation import fulfillment, receivables as ar
from app.transformation.ledger import Ledger


def batch(t=1):
    return fulfillment.fulfill("F-1", t, {"Fleet-A": 40000}, [], 40000, 100_000, True)[
        "rows"
    ]


def issue():
    return ar.settle("F-1", 1, batch(), [], "standard")


def cents(ledger, key):
    return round(ledger.balance(key) * ar.SCALE)


def test_quarterly_cash_timing_and_resume():
    first = issue()
    assert first["gross_cents"] == 4_000_000
    assert first["credit_cents"] == 8000
    assert first["collected_cents"] == first["overdue_cents"] == 0
    assert first["revenue_cents"] == first["closing_cents"] == 3_992_000
    assert first["items"] == first["invoices"]
    ledger = Ledger()
    ar.post(ledger, 1, first)
    assert cents(ledger, "trade_receivable") == 3_992_000
    assert ledger.balance_sheet()["assets"] == ledger.balance("trade_receivable")
    assert ledger.balance_sheet()["balanced"]
    assert ledger.cash_flow_statement(1)["cfo"] == 0
    assert ledger.income_statement(1)["revenue"] == pytest.approx(0.03992)
    restored = Ledger.from_state(json.loads(json.dumps(ledger.to_state())))
    assert ledger.balance_sheet() == restored.balance_sheet()

    before = deepcopy(first)
    standard = ar.settle("F-1", 2, [], first["items"], "standard")
    quick = ar.settle("F-1", 2, [], first["items"], "followup")
    assert first == before
    assert standard["overdue_cents"] == standard["closing_cents"] == 998_000
    assert standard["items"][0]["customer"].endswith("-004")
    assert standard["fee_cents"] == 0
    assert quick["fee_cents"] == ar.FOLLOWUP_FEE == 250_000
    assert quick["overdue_cents"] == quick["closing_cents"] == 0
    assert quick["collected_cents"] == standard["collected_cents"] + 998_000
    ar.post(ledger, 2, standard)
    ar.post(restored, 2, quick)
    assert cents(restored, "unit_run_cost") == ar.FOLLOWUP_FEE
    assert cents(restored, "cash") == 3_992_000 - ar.FOLLOWUP_FEE
    assert (
        ledger.income_statement(2)["revenue"]
        == restored.income_statement(2)["revenue"]
        == 0
    )
    assert restored.balance_sheet()["balanced"]
    last = ar.settle("F-1", 3, [], standard["items"], "standard")
    assert last["collected_cents"] == 998_000 and not last["items"]
    ar.post(ledger, 3, last)
    assert cents(ledger, "cash") == first["revenue_cents"]
    assert "trade_receivable" not in ledger.to_state()["balances"]
    assert "trade_receivable" not in ledger.balance_sheet()
    assert ledger.balance_sheet()["balanced"]


def test_partial_shipment_two_invoices_original_price_and_no_same_round_cash():
    one = fulfillment.fulfill("F-1", 1, {"Retail": 20_000}, [], 2_000, 111, True)
    first = ar.settle("F-1", 1, one["rows"], [], "followup")
    assert len(first["invoices"]) == 1
    assert first["fee_cents"] == 0
    two = fulfillment.fulfill("F-1", 2, {}, one["backlog"], 18_000, 999, True)
    result = ar.settle("F-1", 2, two["rows"], first["items"], "followup")
    assert result["gross_cents"] == 18 * 111
    assert result["invoices"][0]["origin"] == 1
    assert result["invoices"][0]["due_period"] == 3
    assert result["invoices"][0]["order_id"] == first["invoices"][0]["order_id"]
    assert result["invoices"][0]["invoice_id"] != first["invoices"][0]["invoice_id"]
    assert result["collected_cents"] == first["closing_cents"]
    assert result["closing_cents"] == result["revenue_cents"]


def test_total_return_and_half_cent_rounding():
    row = dict(batch()[0], shipped_milli=500, returned_milli=500, price_cents=101)
    result = ar.settle("F-1", 1, [row], [], "standard")
    assert result["gross_cents"] == result["credit_cents"] == 51
    assert not result["items"]
    assert result["revenue_cents"] == 0


@pytest.mark.parametrize(
    "fault", ["duplicate", "prior", "foreign", "age", "return", "amount", "policy"]
)
def test_invalid_documents(fault):
    items = issue()["items"]
    rows = batch(2)
    policy = "standard"
    if fault == "duplicate":
        rows += rows
    elif fault == "prior":
        items += items
    elif fault == "foreign":
        items[0]["customer"] = "other"
    elif fault == "age":
        items[0]["period"] = 2
    elif fault == "return":
        rows[0]["returned_milli"] = 999_999
    elif fault == "amount":
        items[0]["net_cents"] += 1
    else:
        policy = "free"
    with pytest.raises(ValueError):
        ar.settle("F-1", 2, rows, items, policy)


def test_reject_duplicate_cash_or_unreconciled_posting_before_mutating_ledger():
    first = issue()
    result = ar.settle("F-1", 2, batch(2), first["items"], "followup")
    ledger = Ledger()
    with pytest.raises(ValueError, match="Opening"):
        ar.post(ledger, 2, result)
    assert not ledger.entries
    ar.post(ledger, 1, first)
    before = deepcopy(ledger)
    for fault in ("collections", "invoices", "items"):
        damaged = deepcopy(result)
        damaged[fault].append(damaged[fault][0])
        with pytest.raises(ValueError, match="Duplicate"):
            ar.post(ledger, 2, damaged)
        assert ledger == before
    ar.post(ledger, 2, result)
    before = deepcopy(ledger)
    with pytest.raises(ValueError, match="Duplicate"):
        ar.post(ledger, 2, result)
    assert ledger == before
