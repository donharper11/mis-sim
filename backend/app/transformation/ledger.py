"""Double-entry ledger and statement projection for the competitive transformation model.

Balances are carried between rounds; journal entries belong to the round that produced
them and are stored in that round's record through `to_state()` / `from_state()`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

ACCOUNT_TYPES: dict[str, str] = {
    "cash": "asset",
    "inventory": "asset",
    "trade_receivable": "asset",
    "systems_gross": "asset",
    "accum_depreciation": "asset",
    "trade_payable": "liability",
    "receipt_accrual": "liability",
    "capex_payable": "liability",
    "emergency_debt": "liability",
    "contributed_capital": "equity",
    "retained_earnings": "equity",
    "revenue": "income",
    "materials_cogs": "expense",
    "fixed_conversion": "expense",
    "unit_run_cost": "expense",
    "it_opex": "expense",
    "change_expense": "expense",
    "inventory_carry": "expense",
    "flex_cost": "expense",
    "depreciation": "expense",
    "interest_expense": "expense",
    "tax_expense": "expense",
}

INCOME_LINES = [
    "revenue", "materials_cogs", "fixed_conversion", "unit_run_cost", "it_opex",
    "inventory_carry", "flex_cost", "depreciation", "change_expense", "interest_expense",
    "tax_expense",
]
OPERATING_COST_LINES = [
    "materials_cogs", "fixed_conversion", "unit_run_cost", "it_opex", "inventory_carry",
    "flex_cost", "depreciation",
]


@dataclass
class Ledger:
    balances: dict[str, float] = field(default_factory=dict)
    entries: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        for account in ACCOUNT_TYPES:
            self.balances.setdefault(account, 0.0)

    def post(self, round_no: int, description: str, lines: list[tuple[str, float]],
             flow: str, category: str = "other") -> None:
        """Post a balanced journal entry.

        Amounts are debit-positive: assets/expenses positive, liabilities/equity/income
        negative. `flow` is one of operating/investing/financing/noncash.
        """
        clean = [(account, float(amount)) for account, amount in lines if abs(amount) > 1e-12]
        if not clean:
            return
        if abs(sum(amount for _, amount in clean)) > 1e-7:
            raise ValueError(f"unbalanced ledger entry {description}: {clean}")
        for account, _amount in clean:
            if account not in ACCOUNT_TYPES:
                raise ValueError(f"unknown account {account}")
        for account, amount in clean:
            self.balances[account] = self.balances.get(account, 0.0) + amount
        cash_effect = sum(amount for account, amount in clean if account == "cash")
        self.entries.append({
            "round": round_no, "description": description, "lines": clean,
            "flow": flow, "category": category, "cash_effect": cash_effect,
        })

    def balance(self, account: str) -> float:
        return self.balances.get(account, 0.0)

    def assets(self) -> float:
        return sum(self.balances[a] for a in ("cash", "inventory", "systems_gross", "accum_depreciation", "trade_receivable"))

    def liabilities(self) -> float:
        return -sum(self.balances[a] for a in ("capex_payable", "emergency_debt", "trade_payable", "receipt_accrual"))

    def contributed_capital(self) -> float:
        return -self.balances["contributed_capital"]

    def retained_earnings(self) -> float:
        return -sum(self.balances[a] for a in ACCOUNT_TYPES if ACCOUNT_TYPES[a] in ("income", "expense"))

    def equity(self) -> float:
        return self.contributed_capital() + self.retained_earnings()

    def trial_balance_sum(self) -> float:
        return sum(self.balances.values())

    def round_entries(self, round_no: int) -> list[dict[str, Any]]:
        return [entry for entry in self.entries if entry["round"] == round_no]

    def to_state(self) -> dict[str, Any]:
        """Compact JSON state: cumulative balances only (entries live in the round record)."""
        return {"balances": {account: float(self.balances.get(account, 0.0)) for account in ACCOUNT_TYPES
                             if account not in ("trade_payable", "receipt_accrual", "trade_receivable") or self.balance(account)}}

    @classmethod
    def from_state(cls, state: dict[str, Any] | None) -> "Ledger":
        """Rebuild a ledger from compact balances; new round entries start empty."""
        data = state or {}
        balances = data.get("balances", data) if isinstance(data, dict) else {}
        ledger = cls()
        for account in ACCOUNT_TYPES:
            ledger.balances[account] = float(balances.get(account, 0.0))
        return ledger

    def round_entries_json(self, round_no: int) -> list[dict[str, Any]]:
        """JSON-safe journal entries for one round (stored in that round's record)."""
        return [
            {
                "round": entry["round"],
                "description": entry["description"],
                "lines": [[account, float(amount)] for account, amount in entry["lines"]],
                "flow": entry["flow"],
                "category": entry["category"],
                "cash_effect": float(entry["cash_effect"]),
            }
            for entry in self.round_entries(round_no)
        ]

    def income_statement(self, round_no: int) -> dict[str, float]:
        entries = self.round_entries(round_no)
        revenue = -sum(amount for entry in entries for account, amount in entry["lines"]
                       if account == "revenue")
        expenses = {}
        for line in INCOME_LINES:
            if line == "revenue":
                continue
            expenses[line] = sum(amount for entry in entries for account, amount in entry["lines"]
                                 if account == line)
        # Recurring operating profit excludes one-time transformation/change costs, which are
        # shown separately below the operating line (training, rollout assets, programs, data
        # actions, strategy/objective change charges).
        op_expenses = sum(expenses[line] for line in OPERATING_COST_LINES)
        operating_profit = revenue - op_expenses
        after_change = operating_profit - expenses["change_expense"]
        pretax = after_change - expenses["interest_expense"]
        net_income = pretax - expenses["tax_expense"]
        out = {"revenue": revenue, **expenses, "operating_profit": operating_profit,
               "operating_profit_after_change": after_change,
               "pretax_income": pretax, "net_income": net_income}
        return out

    def cash_flow_statement(self, round_no: int) -> dict[str, float]:
        entries = self.round_entries(round_no)
        cfo = sum(entry["cash_effect"] for entry in entries if entry["flow"] == "operating")
        cfi = sum(entry["cash_effect"] for entry in entries if entry["flow"] == "investing")
        cff = sum(entry["cash_effect"] for entry in entries if entry["flow"] == "financing")
        net = sum(entry["cash_effect"] for entry in entries)
        return {"cfo": cfo, "cfi": cfi, "cff": cff, "net_change": net,
                "reconciles": abs(cfo + cfi + cff - net) < 1e-7}

    def balance_sheet(self) -> dict[str, float]:
        return {
            "cash": self.balance("cash"),
            "inventory": self.balance("inventory"),
            **({"trade_receivable": self.balance("trade_receivable")} if self.balance("trade_receivable") else {}),
            "systems_gross": self.balance("systems_gross"),
            "accum_depreciation": self.balance("accum_depreciation"),
            "assets": self.assets(),
            **({"trade_payable": -self.balance("trade_payable"), "receipt_accrual": -self.balance("receipt_accrual")}
               if self.balance("trade_payable") or self.balance("receipt_accrual") else {}),
            "capex_payable": -self.balance("capex_payable"),
            "emergency_debt": -self.balance("emergency_debt"),
            "liabilities": self.liabilities(),
            "contributed_capital": self.contributed_capital(),
            "retained_earnings": self.retained_earnings(),
            "equity": self.equity(),
            "balanced": abs(self.assets() - (self.liabilities() + self.equity())) < 1e-6,
        }
