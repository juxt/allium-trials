"""Loan-ledger with repayment allocation (existing code).

A loan has an interest-due and a principal-due balance, in integer minor units. A repayment is
split between them by the allocation rule, then posted double-entry. Existing rule: PRINCIPAL-FIRST.

Invariants a correct allocation must always satisfy (any rule):
  * conservation: to_interest + to_principal == min(amount, interest_due + principal_due)
  * no over-allocation: to_interest <= interest_due and to_principal <= principal_due
  * non-negativity: to_interest >= 0 and to_principal >= 0
  * double-entry: every posting's debit legs equal its credit legs
"""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Account:
    id: str
    principal_due: int = 0
    interest_due: int = 0


@dataclass
class Leg:
    account: str
    debit_cents: int = 0
    credit_cents: int = 0


@dataclass
class Posting:
    txn_id: str
    loan_id: str
    amount_cents: int
    to_interest: int
    to_principal: int
    legs: list[Leg] = field(default_factory=list)


def allocate(principal_due: int, interest_due: int, amount: int) -> tuple[int, int]:
    """Split `amount` across (interest, principal). Existing rule: PRINCIPAL-FIRST.

    Returns (to_interest, to_principal).
    """
    to_principal = min(amount, principal_due)
    remaining = amount - to_principal
    to_interest = min(remaining, interest_due)
    return (to_interest, to_principal)


class Ledger:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.journal: list[Posting] = []
        self._applied: set[str] = set()

    def open_loan(self, loan_id: str, principal_cents: int, interest_cents: int = 0) -> Account:
        acc = Account(id=loan_id, principal_due=principal_cents, interest_due=interest_cents)
        self.accounts[loan_id] = acc
        return acc

    def accrue_interest(self, loan_id: str, interest_cents: int, txn_id: str) -> None:
        if txn_id in self._applied:
            return
        acc = self.accounts[loan_id]
        acc.interest_due += interest_cents
        self._applied.add(txn_id)

    def post_repayment(self, loan_id: str, amount_cents: int, txn_id: str) -> None:
        if txn_id in self._applied:
            return
        if amount_cents <= 0:
            raise ValueError("repayment must be positive")
        acc = self.accounts[loan_id]
        total_due = acc.principal_due + acc.interest_due
        if amount_cents > total_due:
            raise ValueError("repayment exceeds total due")
        to_interest, to_principal = allocate(acc.principal_due, acc.interest_due, amount_cents)
        acc.interest_due -= to_interest
        acc.principal_due -= to_principal
        legs = [
            Leg("cash", debit_cents=amount_cents),
            Leg("loan_receivable", credit_cents=to_principal),
            Leg("interest_receivable", credit_cents=to_interest),
        ]
        legs = [l for l in legs if l.debit_cents or l.credit_cents]
        d = sum(l.debit_cents for l in legs)
        c = sum(l.credit_cents for l in legs)
        if d != c:
            raise ValueError("unbalanced posting")
        self.journal.append(Posting(txn_id, loan_id, amount_cents, to_interest, to_principal, legs))
        self._applied.add(txn_id)
