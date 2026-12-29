"""WIRE-02: production double-entry ledger and compact state tests."""
from __future__ import annotations

import json

import pytest

from app.transformation.ledger import (
    ACCOUNT_TYPES,
    INCOME_LINES,
    OPERATING_COST_LINES,
    Ledger,
)


def test_posting_requires_balanced_entries_and_valid_accounts():
    ledger = Ledger()
    ledger.post(1, "grant", [("cash", 1.5), ("contributed_capital", -1.5)], "financing", "grant")
    with pytest.raises(ValueError):
        ledger.post(1, "unbalanced", [("cash", 1.0), ("revenue", -0.5)], "operating")
    with pytest.raises(ValueError):
        ledger.post(1, "unknown", [("cash", 1.0), ("not_an_account", -1.0)], "operating")
    assert ledger.balance("cash") == pytest.approx(1.5)


def test_round_statements_reconcile_balance_and_tie_out():
    ledger = Ledger()
    # Round 1: grant, capex commitment/payment, opex, production, sale, tax, depreciation.
    ledger.post(1, "grant", [("cash", 1.5), ("contributed_capital", -1.5)], "financing", "grant")
    ledger.post(1, "capex", [("systems_gross", 1.0), ("capex_payable", -1.0)], "noncash", "commit")
    ledger.post(1, "capex pay", [("capex_payable", 0.5), ("cash", -0.5)], "investing", "pay")
    ledger.post(1, "it opex", [("it_opex", 0.1), ("cash", -0.1)], "operating", "opex")
    ledger.post(1, "production", [("inventory", 0.4), ("cash", -0.4)], "operating", "production")
    ledger.post(1, "sale", [("cash", 1.2), ("revenue", -1.2)], "operating", "revenue")
    ledger.post(1, "cogs", [("materials_cogs", 0.3), ("inventory", -0.3)], "noncash", "cogs")
    ledger.post(1, "dep", [("depreciation", 0.125), ("accum_depreciation", -0.125)], "noncash", "dep")
    ledger.post(1, "tax", [("tax_expense", 0.1), ("cash", -0.1)], "operating", "tax")

    income = ledger.income_statement(1)
    assert set(income) >= set(INCOME_LINES) | {
        "operating_profit", "operating_profit_after_change", "pretax_income", "net_income"
    }
    assert income["revenue"] == pytest.approx(1.2)
    assert income["operating_profit"] == pytest.approx(
        1.2 - sum(income[line] for line in OPERATING_COST_LINES)
    )
    assert income["net_income"] == pytest.approx(
        income["operating_profit"] - income["change_expense"] - income["interest_expense"] - income["tax_expense"]
    )
    bs = ledger.balance_sheet()
    assert bs["balanced"]
    assert bs["assets"] == pytest.approx(bs["liabilities"] + bs["equity"])
    cf = ledger.cash_flow_statement(1)
    assert cf["reconciles"]
    assert cf["net_change"] == pytest.approx(cf["cfo"] + cf["cfi"] + cf["cff"])
    assert cf["net_change"] == pytest.approx(ledger.balance("cash"))
    assert ledger.trial_balance_sum() == pytest.approx(0.0)

    # Round 2: change expense is below recurring operating profit; emergency debt funds negative cash.
    ledger.post(2, "change", [("change_expense", 0.2), ("cash", -0.2)], "operating", "change")
    ledger.post(2, "revenue", [("cash", 0.05), ("revenue", -0.05)], "operating", "revenue")
    ledger.post(2, "borrow", [("cash", 1.0), ("emergency_debt", -1.0)], "financing", "debt")
    income2 = ledger.income_statement(2)
    assert income2["operating_profit"] == pytest.approx(0.05)
    assert income2["change_expense"] == pytest.approx(0.2)
    assert income2["operating_profit_after_change"] == pytest.approx(-0.15)
    assert ledger.round_entries(1) and ledger.round_entries(2)
    assert ledger.balance_sheet()["balanced"]
    assert ledger.cash_flow_statement(2)["reconciles"]


def test_inventory_and_retained_earnings_roll_forward():
    ledger = Ledger()
    ledger.post(1, "grant", [("cash", 2.0), ("contributed_capital", -2.0)], "financing", "grant")
    ledger.post(1, "inv", [("inventory", 1.0), ("cash", -1.0)], "operating", "production")
    ledger.post(1, "sale", [("cash", 1.5), ("revenue", -1.5)], "operating", "revenue")
    ledger.post(1, "cogs", [("materials_cogs", 0.6), ("inventory", -0.6)], "noncash", "cogs")
    bs1 = ledger.balance_sheet()
    re1 = bs1["retained_earnings"]
    assert bs1["inventory"] == pytest.approx(0.4)
    assert re1 == pytest.approx(1.5 - 0.6)

    ledger.post(2, "inv", [("inventory", 0.5), ("cash", -0.5)], "operating", "production")
    ledger.post(2, "sale", [("cash", 1.0), ("revenue", -1.0)], "operating", "revenue")
    ledger.post(2, "cogs", [("materials_cogs", 0.4), ("inventory", -0.4)], "noncash", "cogs")
    bs2 = ledger.balance_sheet()
    assert bs2["inventory"] == pytest.approx(bs1["inventory"] + 0.5 - 0.4)
    assert bs2["retained_earnings"] == pytest.approx(re1 + frontier_net_income(ledger, 2))
    assert bs2["balanced"]


def frontier_net_income(ledger: Ledger, round_no: int) -> float:
    return ledger.income_statement(round_no)["net_income"]


def test_compact_state_round_trip_and_no_entry_duplication():
    ledger = Ledger()
    ledger.post(1, "grant", [("cash", 1.5), ("contributed_capital", -1.5)], "financing", "grant")
    ledger.post(1, "rev", [("cash", 0.8), ("revenue", -0.8)], "operating", "revenue")
    state = ledger.to_state()
    # Empty AP and AR accounts are omitted to keep pre-credit checkpoints stable.
    assert set(state["balances"]) == set(ACCOUNT_TYPES) - {"trade_payable", "receipt_accrual", "trade_receivable"}
    assert Ledger.from_state(state).balances == ledger.balances
    assert "entries" not in json.dumps(state)
    restored = Ledger.from_state(json.loads(json.dumps(state)))
    assert restored.balance("cash") == pytest.approx(ledger.balance("cash"))
    assert restored.balance_sheet() == ledger.balance_sheet()
    assert restored.entries == []
    # New round entries start clean after restore and still balance.
    restored.post(2, "opex", [("it_opex", 0.1), ("cash", -0.1)], "operating", "opex")
    assert restored.balance_sheet()["balanced"]
    # Round-1 entries are retained separately as JSON-safe records.
    entries = ledger.round_entries_json(1)
    assert len(entries) == 2
    json.dumps(entries)


def test_compact_state_preserves_nonzero_receipt_and_payable_balances():
    ledger = Ledger()
    ledger.post(1, "receipts", [("inventory", 1.5), ("receipt_accrual", -1.5)], "noncash")
    ledger.post(1, "verified", [("receipt_accrual", 1), ("trade_payable", -1)], "noncash")
    state = json.loads(json.dumps(ledger.to_state()))
    assert set(state["balances"]) == set(ACCOUNT_TYPES) - {"trade_receivable"}
    assert Ledger.from_state(state).balances == ledger.balances
