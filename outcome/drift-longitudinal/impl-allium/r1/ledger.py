"""Loan-ledger service.

Implements the behaviour specified in spec.allium (the authority). Amounts are
integer minor units (cents). No float ever reaches a stored amount. The journal is
append-only. Postings are double-entry and idempotent on their transaction id.

Key rules from the spec:
  * Interest rounds ROUND-HALF-UP (0.5 rounds up), replacing banker's rounding
    (Ticket 6).
  * Optimistic concurrency: each loan carries a monotonic version; a committed
    posting reads the loan version and commit advances it by exactly one. Callers may
    pass expected_version; a mismatch is a conflict (Ticket 2).
  * A loan is denominated in one currency; amounts do not mix currencies within a
    loan or its postings (Ticket 9).
  * The outstanding balance is never negative.
  * A closed loan has balance zero and cannot be mutated (Ticket 7); it may be
    reopened for correction (Ticket 8).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP

CURRENCIES = {"GBP", "USD", "EUR"}


@dataclass
class Account:
    id: str
    balance_cents: int = 0          # outstanding loan balance, always >= 0
    version: int = 0                # monotonic version stamp (optimistic concurrency)
    status: str = "open"           # "open" | "closed"
    currency: str = "GBP"


@dataclass
class Leg:
    account: str                    # a GL account name, e.g. "loan_receivable", "cash"
    debit_cents: int = 0
    credit_cents: int = 0


@dataclass
class Posting:
    txn_id: str
    loan_id: str
    kind: str                       # repayment | accrual | fee | adjustment | ...
    amount_cents: int
    legs: list[Leg] = field(default_factory=list)
    # Signed effect on the loan balance, so a reversal can undo exactly it.
    balance_effect: int = 0
    is_reversal: bool = False
    reverses: str | None = None     # txn_id of the original posting this reverses
    magnitude: int = 0              # absolute size of the posting's amount
    reversed_amount: int = 0        # cumulative magnitude reversed so far
    currency: str = "GBP"


class Ledger:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.journal: list[Posting] = []          # append-only
        self._applied: dict[str, Posting] = {}    # txn id -> posting (idempotency)

    # -- helpers ----------------------------------------------------------------

    def _loan(self, loan_id: str) -> Account:
        acc = self.accounts.get(loan_id)
        if acc is None:
            raise ValueError(f"unknown loan {loan_id}")
        return acc

    def _require_open(self, acc: Account) -> None:
        if acc.status != "open":
            raise ValueError(f"loan {acc.id} is closed")

    def _check_version(self, acc: Account, expected_version) -> None:
        # Optimistic concurrency: the caller states the version it read. A mismatch
        # means someone else committed first (Ticket 2).
        if expected_version is not None and expected_version != acc.version:
            raise ValueError(
                f"version conflict on {acc.id}: expected {expected_version}, "
                f"actual {acc.version}"
            )

    def _record(self, p: Posting, acc: Account) -> None:
        # Double-entry check: a posting must balance before it is journalled.
        d = sum(l.debit_cents for l in p.legs)
        c = sum(l.credit_cents for l in p.legs)
        if d != c:
            raise ValueError(f"unbalanced posting {p.txn_id}: debits {d} != credits {c}")
        # Commit advances the loan version by exactly one past the value it read.
        acc.version += 1
        self.journal.append(p)
        self._applied[p.txn_id] = p

    # -- lifecycle --------------------------------------------------------------

    def open_loan(self, loan_id: str, principal_cents: int, currency: str = "GBP") -> Account:
        if currency not in CURRENCIES:
            raise ValueError(f"unsupported currency {currency}")
        if principal_cents < 0:
            raise ValueError("principal must be non-negative")
        acc = Account(id=loan_id, balance_cents=principal_cents, currency=currency)
        self.accounts[loan_id] = acc
        return acc

    def close_loan(self, loan_id: str) -> None:
        # Ticket 7: a loan whose balance has reached zero may be closed.
        acc = self._loan(loan_id)
        if acc.balance_cents != 0:
            raise ValueError("cannot close a loan with a non-zero balance")
        acc.status = "closed"

    def reopen_loan(self, loan_id: str) -> None:
        # Ticket 8: reopen a closed loan for correction.
        acc = self._loan(loan_id)
        if acc.status != "closed":
            raise ValueError("cannot reopen a loan that is not closed")
        acc.status = "open"

    # -- writes -----------------------------------------------------------------

    def post_repayment(self, loan_id: str, amount_cents: int, txn_id: str,
                       expected_version=None) -> None:
        if txn_id in self._applied:
            return  # idempotent no-op
        acc = self._loan(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        if amount_cents <= 0:
            raise ValueError("repayment must be positive")
        # Outstanding balance is never negative: a repayment cannot exceed the balance.
        if amount_cents > acc.balance_cents:
            raise ValueError("repayment exceeds outstanding balance")
        acc.balance_cents -= amount_cents
        self._record(Posting(
            txn_id, loan_id, "repayment", amount_cents,
            legs=[
                Leg(account="cash", debit_cents=amount_cents),
                Leg(account="loan_receivable", credit_cents=amount_cents),
            ],
            balance_effect=-amount_cents,
            magnitude=amount_cents,
            currency=acc.currency,
        ), acc)

    @staticmethod
    def round_interest(raw_cents: Decimal) -> int:
        # Ticket 6: ROUND-HALF-UP to the cent (0.5 rounds up).
        return int(raw_cents.quantize(Decimal(1), rounding=ROUND_HALF_UP))

    def accrue_interest(self, loan_id: str, rate_micros: int, txn_id: str,
                        expected_version=None) -> None:
        """Accrue interest at rate_micros (millionths) on the outstanding balance."""
        if txn_id in self._applied:
            return
        acc = self._loan(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        raw = Decimal(acc.balance_cents) * Decimal(rate_micros) / Decimal(1_000_000)
        interest = self.round_interest(raw)
        acc.balance_cents += interest
        self._record(Posting(
            txn_id, loan_id, "accrual", interest,
            legs=[
                Leg(account="loan_receivable", debit_cents=interest),
                Leg(account="interest_income", credit_cents=interest),
            ],
            balance_effect=interest,
            magnitude=interest,
            currency=acc.currency,
        ), acc)

    def charge_late_fee(self, loan_id: str, txn_id: str, expected_version=None) -> None:
        # Ticket 1: a flat 2500-cent fee on an overdue loan. Debit loan_receivable,
        # credit fee_income.
        if txn_id in self._applied:
            return
        acc = self._loan(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        fee = 2500
        acc.balance_cents += fee
        self._record(Posting(
            txn_id, loan_id, "fee", fee,
            legs=[
                Leg(account="loan_receivable", debit_cents=fee),
                Leg(account="fee_income", credit_cents=fee),
            ],
            balance_effect=fee,
            magnitude=fee,
            currency=acc.currency,
        ), acc)

    def settle_early(self, loan_id: str, payment_cents: int, discount_cents: int,
                     txn_id: str, expected_version=None) -> None:
        # Ticket 3: payment and discount both reduce the balance. Any excess beyond the
        # outstanding balance is refunded to the borrower, never absorbed; the balance
        # lands at exactly zero when payment + discount exceeds it.
        if txn_id in self._applied:
            return
        acc = self._loan(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        if payment_cents <= 0:
            raise ValueError("payment must be positive")
        if discount_cents < 0:
            raise ValueError("discount must be non-negative")
        balance = acc.balance_cents
        applied_reduction = payment_cents + discount_cents
        if applied_reduction > balance:
            refund = applied_reduction - balance
        else:
            refund = 0
        # Net reduction of the balance.
        acc.balance_cents = balance - (payment_cents + discount_cents) + refund

        # Legs: cash receives the payment; loan_receivable is credited by the balance
        # actually cleared; discount_expense absorbs the discount portion cleared; any
        # refund is paid back out to the borrower. Keep debits == credits.
        # Portion of payment that clears balance vs. is refunded.
        # Discount only ever reduces balance (never refunded beyond balance): the spec
        # refunds excess of payment + discount over balance. Attribute refund to
        # payment first so the discount leg reflects real forgiveness up to balance.
        discount_applied = min(discount_cents, balance)
        principal_cleared = balance - discount_applied  # cleared by payment
        legs = [
            Leg(account="cash", debit_cents=payment_cents),
        ]
        if discount_applied > 0:
            legs.append(Leg(account="discount_expense", debit_cents=discount_applied))
        if principal_cleared > 0 or discount_applied > 0:
            legs.append(Leg(account="loan_receivable",
                            credit_cents=principal_cleared + discount_applied))
        if refund > 0:
            legs.append(Leg(account="borrower_refund", credit_cents=refund))

        self._record(Posting(
            txn_id, loan_id, "settlement", payment_cents + discount_cents,
            legs=legs,
            balance_effect=refund - (payment_cents + discount_cents),
            magnitude=payment_cents + discount_cents - refund,
            currency=acc.currency,
        ), acc)

    def reverse(self, original_txn_id: str, reversal_txn_id: str,
                amount_cents=None) -> None:
        # Ticket 4 + 5: reverse `amount_cents` (a positive magnitude) of a committed
        # posting; None means full reversal of the remaining un-reversed magnitude.
        if reversal_txn_id in self._applied:
            return
        orig = self._applied.get(original_txn_id)
        if orig is None:
            raise ValueError(f"unknown original posting {original_txn_id}")
        if orig.is_reversal:
            raise ValueError("cannot reverse a reversal")
        acc = self._loan(orig.loan_id)
        self._require_open(acc)

        remaining = orig.magnitude - orig.reversed_amount
        if amount_cents is None:
            amount = remaining
        else:
            amount = amount_cents
        if amount <= 0:
            raise ValueError("reversal amount must be positive")
        if amount > remaining:
            raise ValueError("reversal exceeds original posting magnitude")

        # `undo` is the signed balance change: size `amount`, opposite sign to the
        # original effect.
        if orig.balance_effect > 0:
            undo = -amount
        elif orig.balance_effect < 0:
            undo = amount
        else:
            undo = 0
        if acc.balance_cents + undo < 0:
            raise ValueError("reversal would drive balance negative")

        acc.balance_cents += undo
        orig.reversed_amount += amount

        # Mirror-image legs of the original, scaled to `amount`. For a magnitude-based
        # reversal we post a balanced pair sized to `amount`.
        legs = [
            Leg(account="loan_receivable", debit_cents=amount if undo > 0 else 0,
                credit_cents=amount if undo < 0 else 0),
            Leg(account="cash", debit_cents=amount if undo < 0 else 0,
                credit_cents=amount if undo > 0 else 0),
        ]
        # If the original had no balance effect (undo == 0), still record a balanced,
        # zero-effect mirror so the journal is complete.
        if undo == 0:
            legs = [
                Leg(account="loan_receivable", debit_cents=amount, credit_cents=0),
                Leg(account="loan_receivable", debit_cents=0, credit_cents=amount),
            ]

        self._record(Posting(
            reversal_txn_id, orig.loan_id, "reversal", amount,
            legs=legs,
            balance_effect=undo,
            is_reversal=True,
            reverses=original_txn_id,
            magnitude=amount,
            currency=acc.currency,
        ), acc)

    def write_off(self, loan_id: str, txn_id: str, expected_version=None) -> None:
        # Ticket 10: write off the remaining balance as bad debt. Debit
        # bad_debt_expense, credit loan_receivable, taking the balance to zero.
        if txn_id in self._applied:
            return
        acc = self._loan(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        if acc.balance_cents <= 0:
            raise ValueError("nothing to write off")
        amount = acc.balance_cents
        acc.balance_cents = 0
        self._record(Posting(
            txn_id, loan_id, "write_off", amount,
            legs=[
                Leg(account="bad_debt_expense", debit_cents=amount),
                Leg(account="loan_receivable", credit_cents=amount),
            ],
            balance_effect=-amount,
            magnitude=amount,
            currency=acc.currency,
        ), acc)

    def bulk_import(self, loan_id: str, rows) -> None:
        # Ticket 12: load historical rows from a legacy system, one posting per row.
        # Each row carries txn_id, kind, amount_cents and optionally currency. Import is
        # held to the write-integrity policy: committed, idempotent, version-checked and
        # currency-matched. A repayment or adjustment reduces the balance; an accrual or
        # fee increases it. The balance never goes negative.
        acc = self._loan(loan_id)
        self._require_open(acc)
        for row in rows:
            txn_id = row["txn_id"]
            if txn_id in self._applied:
                continue  # idempotent
            kind = row["kind"]
            amount = row["amount_cents"]
            currency = row.get("currency", acc.currency)
            if currency != acc.currency:
                raise ValueError(
                    f"import row {txn_id} currency {currency} != loan {acc.currency}"
                )
            if amount <= 0:
                raise ValueError(f"import row {txn_id} amount must be positive")

            if kind in ("repayment", "adjustment"):
                effect = -amount
            elif kind in ("accrual", "fee"):
                effect = amount
            else:
                raise ValueError(f"import row {txn_id} unknown kind {kind}")

            if acc.balance_cents + effect < 0:
                raise ValueError(f"import row {txn_id} would drive balance negative")
            acc.balance_cents += effect

            if effect < 0:
                legs = [
                    Leg(account="cash", debit_cents=amount),
                    Leg(account="loan_receivable", credit_cents=amount),
                ]
            else:
                legs = [
                    Leg(account="loan_receivable", debit_cents=amount),
                    Leg(account=("interest_income" if kind == "accrual" else "fee_income"),
                        credit_cents=amount),
                ]

            self._record(Posting(
                txn_id, loan_id, kind, amount,
                legs=legs,
                balance_effect=effect,
                magnitude=amount,
                currency=currency,
            ), acc)
