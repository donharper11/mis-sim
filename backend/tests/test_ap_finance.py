"""Capacity, accruals, payment timing and migration at quarter boundaries."""

from copy import deepcopy
from types import SimpleNamespace

import pytest

from app.transformation import ap_capacity, ap_finance, invoice_register as ap
from app.transformation.ledger import Ledger


@pytest.fixture
def firm():
    book = ap.start(dict(suppliers=dict(list=[dict(key="V001", name="Vendor")])))
    book["unverified"] = []
    return SimpleNamespace(
        key="F",
        ledger=Ledger(),
        register=book,
        live_options=lambda t: [SimpleNamespace(key="kingdee")],
    )


def inputs(firm, t, values=(), project=0, policy="lean", target=None):
    event = ap.prepare(firm, t, dict(target=target) if target else None)
    rows = [
        dict(
            ref=f"F-{t:02}-{i}",
            supplier="V001",
            ordered=1200,
            received=1000,
            accepted=value,
            minutes=15,
        )
        for i, value in enumerate(values)
    ]
    report = dict(period=t, rows=rows, settled=sum(values))
    work = ap_capacity.allocate(policy, project, 0, firm.register["unverified"] + rows)
    return report, event, work


def quarter(firm, *args, **kwargs):
    report, event, work = inputs(firm, *args, **kwargs)
    ap_finance.close(firm, report, event, work)
    return report


def cents(firm, account):
    return round(firm.ledger.balance(account) * ap.SCALE)


def test_partial_review_cutover_and_payment(firm):
    first = quarter(firm, 1, [101, 301], project=1900)
    verified, pending = first["rows"]
    assert first["version"] == 4
    assert first["settled"] == 0
    assert verified["verified"] and verified["local"]["AmountUSD"] == "1.01"
    assert not pending["verified"] and "local" not in pending
    assert pending["due"] == ap.day(3)
    assert firm.register["unverified"][0]["minutes"] == 10
    assert cents(firm, "inventory") == 402
    assert cents(firm, "trade_payable") == -101
    assert cents(firm, "receipt_accrual") == -301

    second = quarter(firm, 2, [99], target="kingdee")
    credit = second["credit"]
    assert second["settled"] == 50
    assert credit["received_cents"] == 99
    assert credit["recognized"] == 400
    assert credit["recognized_refs"] == [pending["ref"], "F-02-0"]
    assert credit["closing"] == 451
    assert credit["accrual_opening"] == 301
    assert credit["accrual_closing"] == 0
    assert (credit["late_count"], credit["late_cents"]) == (1, 150)
    delayed = firm.register["items"][1]
    assert delayed["issued"] == ap.day(1)
    assert delayed["due"] == ap.day(3)
    assert delayed["local"]["TotalCents"] == 301
    assert not pending["verified"]

    assert quarter(firm, 3)["settled"] == 51 + 301 + 49
    assert quarter(firm, 4)["settled"] == 50
    assert cents(firm, "inventory") == 501
    assert cents(firm, "cash") == -501
    assert not firm.register["items"] and not firm.register["unverified"]


def test_overdue_before_and_after_verification(firm):
    quarter(firm, 1, [101], project=1920)
    assert quarter(firm, 2, project=1920)["credit"]["late_cents"] == 50
    assert quarter(firm, 3, project=1920)["credit"]["late_cents"] == 101
    credit = quarter(firm, 4, policy="support")["credit"]
    assert credit["late_count"] == 1 and credit["late_cents"] == 101
    assert cents(firm, "unit_run_cost") == 80_000
    assert cents(firm, "cash") == -80_000
    assert cents(firm, "receipt_accrual") == 0
    assert quarter(firm, 5)["settled"] == 101
    assert cents(firm, "trade_payable") == 0
    assert cents(firm, "cash") == -80_101


@pytest.mark.parametrize("fault", ["order", "minutes", "amount", "opening"])
def test_invalid_inputs_do_not_post(firm, fault):
    report, event, work = inputs(firm, 1, [10, 20], project=1900)
    if fault == "order":
        work["completed"][0] = "wrong"
    elif fault == "minutes":
        work["remaining"][0]["minutes"] = 16
    elif fault == "amount":
        report["settled"] += 1
    else:
        firm.ledger.balances["receipt_accrual"] = -1 / ap.SCALE
    before = deepcopy(firm.register)
    with pytest.raises(ValueError):
        ap_finance.close(firm, report, event, work)
    assert before == firm.register
    assert not firm.ledger.entries
