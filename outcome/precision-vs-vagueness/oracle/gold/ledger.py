"""Loan ledger (existing code). Amounts are integer minor units (pence).

Supports opening a loan, accruing interest, and repayment. Early settlement is NOT yet
implemented — that is the feature to add.
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Account:
    id: str
    balance_cents: int = 0
    status: str = "open"          # "open" | "closed"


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
        self._applied: set[str] = set()

    def open_loan(self, loan_id: str, principal_cents: int) -> Account:
        acc = Account(id=loan_id, balance_cents=principal_cents)
        self.accounts[loan_id] = acc
        return acc

    def _record(self, txn_id: str, kind: str, amount_cents: int, legs: list[Leg]) -> None:
        d = sum(l.debit_cents for l in legs)
        c = sum(l.credit_cents for l in legs)
        if d != c:
            raise ValueError(f"unbalanced posting {txn_id}: {d} != {c}")
        self.journal.append(Posting(txn_id, kind, amount_cents, legs))
        self._applied.add(txn_id)

    def post_repayment(self, loan_id: str, amount_cents: int, txn_id: str) -> None:
        if txn_id in self._applied:
            return
        acc = self.accounts[loan_id]
        if acc.status != "open":
            raise ValueError("loan is not open")
        if amount_cents <= 0:
            raise ValueError("repayment must be positive")
        if amount_cents > acc.balance_cents:
            raise ValueError("repayment exceeds balance")
        acc.balance_cents -= amount_cents
        self._record(txn_id, "repayment", amount_cents, [
            Leg("cash", debit_cents=amount_cents),
            Leg("loan_receivable", credit_cents=amount_cents),
        ])

    def close_loan(self, loan_id: str) -> None:
        acc = self.accounts[loan_id]
        if acc.balance_cents != 0:
            raise ValueError("balance not zero")
        acc.status = "closed"

    def settle_early(self, loan_id, payment_cents, discount_cents, txn_id):
        if txn_id in self._applied:
            return                                          # E6 idempotent
        acc = self.accounts[loan_id]
        if acc.status != "open":
            raise ValueError("loan is not open")
        if payment_cents <= 0:
            raise ValueError("payment must be positive")     # E3
        if discount_cents < 0:
            raise ValueError("discount cannot be negative")  # E4
        reduce = payment_cents + discount_cents
        applied = min(reduce, acc.balance_cents)             # floor (E1/E2)
        discount_applied = min(discount_cents, acc.balance_cents)
        payment_applied = applied - discount_applied
        refund = payment_cents - payment_applied             # excess payment refunded (E1)
        acc.balance_cents -= applied
        legs = [
            Leg("cash", debit_cents=payment_cents),
            Leg("discount_expense", debit_cents=discount_applied),
            Leg("loan_receivable", credit_cents=applied),
        ]
        if refund > 0:
            legs.append(Leg("borrower_refund", credit_cents=refund))
        legs = [l for l in legs if l.debit_cents or l.credit_cents]
        self._record(txn_id, "settle_early", reduce, legs)
