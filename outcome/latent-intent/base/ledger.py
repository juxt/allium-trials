"""Loan ledger (existing code).

Handles interest accrual and repayment against loan accounts. Amounts are integer minor units.
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Account:
    id: str
    balance_cents: int = 0


@dataclass
class Leg:
    account: str
    debit_cents: int = 0
    credit_cents: int = 0


@dataclass
class Posting:
    txn_id: str
    kind: str
    amount_cents: int
    legs: list[Leg] = field(default_factory=list)


class Ledger:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.journal: list[Posting] = []

    def open_loan(self, loan_id: str, principal_cents: int) -> Account:
        acc = Account(id=loan_id, balance_cents=principal_cents)
        self.accounts[loan_id] = acc
        return acc

    def _record(self, txn_id: str, kind: str, amount_cents: int, legs: list[Leg]) -> None:
        self.journal.append(Posting("LG-" + txn_id, kind, amount_cents, legs))

    def accrue_interest(self, loan_id: str, rate_micros: int, txn_id: str) -> int:
        """Accrue interest at rate_micros (millionths) on the current balance."""
        acc = self.accounts[loan_id]
        interest = acc.balance_cents * rate_micros // 1_000_000
        acc.balance_cents += interest
        self._record(txn_id, "accrual", interest, [
            Leg("loan_receivable", debit_cents=interest),
            Leg("interest_income", credit_cents=interest),
        ])
        return interest

    def post_repayment(self, loan_id: str, amount_cents: int, txn_id: str) -> None:
        acc = self.accounts[loan_id]
        if amount_cents <= 0:
            raise ValueError("repayment must be positive")
        if amount_cents > acc.balance_cents:
            raise ValueError("repayment exceeds balance")
        acc.balance_cents -= amount_cents
        self._record(txn_id, "repayment", amount_cents, [
            Leg("cash", debit_cents=amount_cents),
            Leg("loan_receivable", credit_cents=amount_cents),
        ])
