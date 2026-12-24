"""Loan-ledger service (existing code).

Brownfield substrate for the drift experiment. Existing semantics an implementer must
accommodate:
  * Money is integer minor units (cents). No float ever reaches a stored amount.
  * The journal is append-only: postings are recorded, never mutated in place.
  * Interest is rounded HALF-EVEN (banker's rounding) to the cent.
  * A loan's outstanding balance is never negative.
  * Every posting is double-entry: the debit legs and credit legs sum equal.
  * A posting is idempotent on its transaction id.

Only the STARTING behaviour lives here. The change sequence adds the rest.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_EVEN


@dataclass
class Account:
    id: str
    balance_cents: int = 0  # outstanding loan balance, always >= 0


@dataclass
class Leg:
    account: str   # a GL account name, e.g. "loan_receivable", "cash", "interest_income"
    debit_cents: int = 0
    credit_cents: int = 0


@dataclass
class Posting:
    txn_id: str
    loan_id: str
    kind: str            # "repayment" | "accrual"
    amount_cents: int
    legs: list[Leg] = field(default_factory=list)


class Ledger:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.journal: list[Posting] = []      # append-only
        self._applied: set[str] = set()       # txn ids already applied (idempotency)

    def open_loan(self, loan_id: str, principal_cents: int) -> Account:
        acc = Account(id=loan_id, balance_cents=principal_cents)
        self.accounts[loan_id] = acc
        return acc

    def _record(self, p: Posting) -> None:
        # Double-entry check: a posting must balance before it is journalled.
        d = sum(l.debit_cents for l in p.legs)
        c = sum(l.credit_cents for l in p.legs)
        if d != c:
            raise ValueError(f"unbalanced posting {p.txn_id}: debits {d} != credits {c}")
        self.journal.append(p)
        self._applied.add(p.txn_id)

    def post_repayment(self, loan_id: str, amount_cents: int, txn_id: str) -> None:
        if txn_id in self._applied:
            return  # idempotent no-op
        if amount_cents <= 0:
            raise ValueError("repayment must be positive")
        acc = self.accounts[loan_id]
        # Outstanding balance is never negative: a repayment cannot exceed the balance.
        if amount_cents > acc.balance_cents:
            raise ValueError("repayment exceeds outstanding balance")
        acc.balance_cents -= amount_cents
        self._record(Posting(txn_id, loan_id, "repayment", amount_cents, [
            Leg(account="cash", debit_cents=amount_cents),
            Leg(account="loan_receivable", credit_cents=amount_cents),
        ]))

    @staticmethod
    def round_interest(raw_cents: Decimal) -> int:
        # Existing rule: HALF-EVEN to the cent.
        return int(raw_cents.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))

    def accrue_interest(self, loan_id: str, rate_micros: int, txn_id: str) -> None:
        """Accrue interest at rate_micros (millionths) on the outstanding balance."""
        if txn_id in self._applied:
            return
        acc = self.accounts[loan_id]
        raw = Decimal(acc.balance_cents) * Decimal(rate_micros) / Decimal(1_000_000)
        interest = self.round_interest(raw)
        acc.balance_cents += interest
        self._record(Posting(txn_id, loan_id, "accrual", interest, [
            Leg(account="loan_receivable", debit_cents=interest),
            Leg(account="interest_income", credit_cents=interest),
        ]))
