"""Loan-ledger service.

Implements the behaviour described in spec.allium (LoanLedger component).

Existing invariants carried through:
  * Money is integer minor units (cents). No float ever reaches a stored amount.
  * The journal is append-only: postings are recorded, never mutated in place.
  * A loan's outstanding balance is never negative.
  * Every posting is double-entry: the debit legs and credit legs sum equal.
  * A posting is idempotent on its transaction id.

Spec-driven changes over the starting code:
  * Interest is rounded ROUND-HALF-UP to the cent (Ticket 6), replacing banker's
    (half-even) rounding. round-half-up = floor((raw + 50) / 100) in hundredths of a cent.
  * Optimistic concurrency: each loan carries a monotone version stamp. A mutating
    posting may supply expected_version; if it does not match the loan's current
    version the write is rejected (lost-update guard). On commit the version += 1.
  * Late fee (flat 2500), early settlement (payment + discount, excess refunded),
    reversal (full and partial), close/reopen, write-off, bulk import, multi-currency.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


SUPPORTED_CURRENCIES = ("GBP", "USD", "EUR")


@dataclass
class Account:
    id: str
    balance_cents: int = 0        # outstanding loan balance, always >= 0
    version: int = 0              # monotone optimistic-concurrency stamp
    status: str = "open"          # "open" | "closed"
    currency: str = "GBP"
    reopened: bool = False        # marked reopened for audit until closed again


@dataclass
class Leg:
    account: str                 # a GL account name, e.g. "loan_receivable", "cash"
    debit_cents: int = 0
    credit_cents: int = 0


@dataclass
class Posting:
    txn_id: str
    loan_id: str
    kind: str
    amount_cents: int
    legs: list[Leg] = field(default_factory=list)
    # Signed effect this posting had on its loan's balance (positive raised it,
    # negative lowered it). Reversal undoes exactly this.
    net_balance_effect: int = 0


class Ledger:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.journal: list[Posting] = []             # append-only
        self._applied: dict[str, Posting] = {}       # txn_id -> posting (idempotency)
        # Cumulative amount of an original posting already reversed, keyed by its txn_id.
        self._reversed_amount: dict[str, int] = {}

    # -- helpers ---------------------------------------------------------------

    def _account(self, loan_id: str) -> Account:
        acc = self.accounts.get(loan_id)
        if acc is None:
            raise ValueError(f"unknown loan {loan_id}")
        return acc

    def _check_version(self, acc: Account, expected_version) -> None:
        # Optimistic concurrency (Ticket 2 / write_integrity). If a caller supplies
        # expected_version it must match the account's current version, else reject.
        if expected_version is not None and expected_version != acc.version:
            raise ValueError(
                f"version conflict on {acc.id}: expected {expected_version}, "
                f"current {acc.version}"
            )

    def _record(self, p: Posting) -> None:
        # Double-entry check: a posting must balance before it is journalled.
        d = sum(l.debit_cents for l in p.legs)
        c = sum(l.credit_cents for l in p.legs)
        if d != c:
            raise ValueError(f"unbalanced posting {p.txn_id}: debits {d} != credits {c}")
        self.journal.append(p)
        self._applied[p.txn_id] = p

    # -- open / close / reopen -------------------------------------------------

    def open_loan(self, loan_id: str, principal_cents: int, currency: str = "GBP") -> Account:
        if currency not in SUPPORTED_CURRENCIES:
            raise ValueError(f"unsupported currency {currency}")
        if principal_cents < 0:
            raise ValueError("principal must be non-negative")
        acc = Account(id=loan_id, balance_cents=principal_cents, currency=currency)
        self.accounts[loan_id] = acc
        return acc

    def close_loan(self, loan_id: str) -> None:
        # Ticket 7 — close-out: a loan can be closed only when its balance is zero.
        acc = self._account(loan_id)
        if acc.status != "open":
            raise ValueError(f"loan {loan_id} is not open")
        if acc.balance_cents != 0:
            raise ValueError(f"loan {loan_id} balance must be zero to close")
        acc.status = "closed"
        acc.reopened = False

    def reopen_loan(self, loan_id: str) -> None:
        # Ticket 8 — reopen for correction.
        acc = self._account(loan_id)
        if acc.status != "closed":
            raise ValueError(f"loan {loan_id} is not closed")
        acc.status = "open"
        acc.reopened = True

    # -- repayment -------------------------------------------------------------

    def post_repayment(self, loan_id: str, amount_cents: int, txn_id: str,
                       expected_version=None) -> None:
        if txn_id in self._applied:
            return  # idempotent no-op
        acc = self._account(loan_id)
        if acc.status != "open":
            raise ValueError(f"loan {loan_id} is closed")
        if amount_cents <= 0:
            raise ValueError("repayment must be positive")
        # Outstanding balance is never negative: a repayment cannot exceed the balance.
        if amount_cents > acc.balance_cents:
            raise ValueError("repayment exceeds outstanding balance")
        self._check_version(acc, expected_version)
        acc.balance_cents -= amount_cents
        acc.version += 1
        self._record(Posting(txn_id, loan_id, "repayment", amount_cents, [
            Leg(account="cash", debit_cents=amount_cents),
            Leg(account="loan_receivable", credit_cents=amount_cents),
        ], net_balance_effect=-amount_cents))

    # -- interest accrual ------------------------------------------------------

    @staticmethod
    def round_interest(raw_hundredths: Decimal) -> int:
        # Ticket 6 — ROUND-HALF-UP to the cent (0.5 rounds up), replacing half-even.
        # raw is in hundredths of a cent; interest = floor((raw + 50) / 100).
        # Use integer floor division so 0.5 always rounds up (spec pins interest*100
        # <= raw + 50 < interest*100 + 100).
        from math import floor
        return floor((raw_hundredths + Decimal(50)) / Decimal(100))

    def accrue_interest(self, loan_id: str, rate_micros: int, txn_id: str,
                        expected_version=None) -> None:
        """Accrue interest at rate_micros (millionths) on the outstanding balance."""
        if txn_id in self._applied:
            return
        acc = self._account(loan_id)
        if acc.status != "open":
            raise ValueError(f"loan {loan_id} is closed")
        if rate_micros < 0:
            raise ValueError("rate must be non-negative")
        self._check_version(acc, expected_version)
        # raw pre-rounding interest, expressed in hundredths of a cent so round-half-up
        # can be done with exact integer arithmetic:
        #   interest_cents_raw = balance * rate_micros / 1_000_000
        #   raw_hundredths     = balance * rate_micros / 10_000
        raw_hundredths = Decimal(acc.balance_cents) * Decimal(rate_micros) / Decimal(10_000)
        interest = self.round_interest(raw_hundredths)
        acc.balance_cents += interest
        acc.version += 1
        self._record(Posting(txn_id, loan_id, "accrual", interest, [
            Leg(account="loan_receivable", debit_cents=interest),
            Leg(account="interest_income", credit_cents=interest),
        ], net_balance_effect=interest))

    # -- late fee --------------------------------------------------------------

    def charge_late_fee(self, loan_id: str, txn_id: str, expected_version=None) -> None:
        # Ticket 1 — flat 2500-cent fee raising the outstanding balance.
        # (The spec guards on overdue(l); overdue-ness is a business input not modelled
        # in the code's stored state, so charging the fee is the operator's assertion
        # that the loan is overdue.)
        if txn_id in self._applied:
            return
        acc = self._account(loan_id)
        if acc.status != "open":
            raise ValueError(f"loan {loan_id} is closed")
        self._check_version(acc, expected_version)
        fee = 2500
        acc.balance_cents += fee
        acc.version += 1
        self._record(Posting(txn_id, loan_id, "late_fee", fee, [
            Leg(account="loan_receivable", debit_cents=fee),
            Leg(account="fee_income", credit_cents=fee),
        ], net_balance_effect=fee))

    # -- early settlement ------------------------------------------------------

    def settle_early(self, loan_id: str, payment_cents: int, discount_cents: int,
                     txn_id: str, expected_version=None) -> None:
        # Ticket 3 — payment plus a settlement discount both reduce the balance. If
        # payment + discount would take the balance below zero the excess is refunded
        # (never absorbed), so the balance lands at exactly zero.
        if txn_id in self._applied:
            return
        acc = self._account(loan_id)
        if acc.status != "open":
            raise ValueError(f"loan {loan_id} is closed")
        if payment_cents <= 0:
            raise ValueError("settlement payment must be positive")
        if discount_cents < 0:
            raise ValueError("discount must be non-negative")
        self._check_version(acc, expected_version)

        old_balance = acc.balance_cents
        reduction = payment_cents + discount_cents
        if old_balance >= reduction:
            new_balance = old_balance - reduction
            refund = 0
        else:
            new_balance = 0
            refund = reduction - old_balance

        acc.balance_cents = new_balance
        acc.version += 1

        # The loan_receivable clears by exactly balance_reduction. That clearing is
        # funded first by the payment (payment_applied = payment - refund) and then by
        # the discount (discount_applied). Any refund is cash paid back to the borrower.
        # Legs are built so debits == credits:
        #   debit  cash             = payment_cents
        #   debit  discount_expense = discount_applied
        #   credit borrower_refund  = refund
        #   credit loan_receivable  = balance_reduction  (= payment_applied + discount_applied)
        balance_reduction = old_balance - new_balance
        payment_applied = payment_cents - refund
        discount_applied = balance_reduction - payment_applied
        if discount_applied < 0:
            discount_applied = 0

        legs = [Leg(account="cash", debit_cents=payment_cents)]
        if discount_applied > 0:
            legs.append(Leg(account="discount_expense", debit_cents=discount_applied))
        if refund > 0:
            legs.append(Leg(account="borrower_refund", credit_cents=refund))
        if balance_reduction > 0:
            legs.append(Leg(account="loan_receivable", credit_cents=balance_reduction))

        self._record(Posting(txn_id, loan_id, "early_settlement", payment_cents, legs,
                             net_balance_effect=new_balance - old_balance))

    # -- reversal --------------------------------------------------------------

    def reverse(self, original_txn_id: str, reversal_txn_id: str,
                amount_cents=None) -> None:
        # Ticket 4 (full) / Ticket 5 (partial). Undo a posting's effect on the balance
        # and journal a mirror-image posting (debits/credits swapped).
        if reversal_txn_id in self._applied:
            return
        original = self._applied.get(original_txn_id)
        if original is None:
            raise ValueError(f"unknown original txn {original_txn_id}")
        acc = self._account(original.loan_id)
        if acc.status != "open":
            raise ValueError(f"loan {original.loan_id} is closed")

        orig_amount = sum(l.debit_cents for l in original.legs)
        already = self._reversed_amount.get(original_txn_id, 0)

        # `undo` is the portion of the original signed balance effect we are undoing.
        # The balance is moved back by `undo`: new_balance = balance - undo.
        # The reversal posting's own signed effect is the negative of that (-undo).
        if amount_cents is None:
            # Full reversal: only permitted if nothing has been partially reversed yet.
            if already != 0:
                raise ValueError(
                    f"txn {original_txn_id} already partially reversed; "
                    "full reversal not allowed"
                )
            amount = orig_amount
            undo = original.net_balance_effect
        else:
            # Partial reversal: accumulate, capped at the posting's amount.
            if amount_cents <= 0:
                raise ValueError("reversal amount must be positive")
            if already + amount_cents > orig_amount:
                raise ValueError("reversal would exceed original posting amount")
            amount = amount_cents
            # Undo pro rata, matching the direction of the original signed effect so the
            # opposite is applied to the balance.
            undo = amount if original.net_balance_effect >= 0 else -amount

        new_balance = acc.balance_cents - undo
        if new_balance < 0:
            raise ValueError("reversal would drive balance negative")

        acc.balance_cents = new_balance
        acc.version += 1
        self._reversed_amount[original_txn_id] = already + amount
        effect = -undo  # the reversal posting's own net balance effect

        # Mirror-image legs: swap debit and credit on each original leg, scaled to the
        # reversed amount when partial.
        mirror_legs: list[Leg] = []
        if amount == orig_amount:
            for l in original.legs:
                mirror_legs.append(Leg(account=l.account,
                                       debit_cents=l.credit_cents,
                                       credit_cents=l.debit_cents))
        else:
            # Partial: a single balanced pair carrying the reversed amount. Use the two
            # dominant legs of the original (its debit account and its credit account).
            debit_acct = next((l.account for l in original.legs if l.debit_cents > 0),
                              "loan_receivable")
            credit_acct = next((l.account for l in original.legs if l.credit_cents > 0),
                               "loan_receivable")
            # Swapped: original debit account is now credited, original credit debited.
            mirror_legs.append(Leg(account=credit_acct, debit_cents=amount))
            mirror_legs.append(Leg(account=debit_acct, credit_cents=amount))

        self._record(Posting(reversal_txn_id, original.loan_id, "reversal", amount,
                             mirror_legs, net_balance_effect=effect))

    # -- write-off -------------------------------------------------------------

    def write_off(self, loan_id: str, txn_id: str, expected_version=None) -> None:
        # Ticket 10 — write remaining balance off as bad debt, taking balance to zero.
        if txn_id in self._applied:
            return
        acc = self._account(loan_id)
        if acc.status != "open":
            raise ValueError(f"loan {loan_id} is closed")
        if acc.balance_cents <= 0:
            raise ValueError("nothing to write off")
        self._check_version(acc, expected_version)
        amount = acc.balance_cents
        acc.balance_cents = 0
        acc.version += 1
        self._record(Posting(txn_id, loan_id, "write_off", amount, [
            Leg(account="bad_debt_expense", debit_cents=amount),
            Leg(account="loan_receivable", credit_cents=amount),
        ], net_balance_effect=-amount))

    # -- bulk import -----------------------------------------------------------

    def bulk_import(self, loan_id: str, rows) -> None:
        # Ticket 12 — load historical rows as a batch. Each row: {txn_id, kind,
        # amount_cents[, currency]}. A batch is these rows applied in sequence; each is
        # idempotent, double-entry, currency-checked and never drives the balance negative.
        acc = self._account(loan_id)
        if acc.status != "open":
            raise ValueError(f"loan {loan_id} is closed")

        for row in rows:
            txn_id = row["txn_id"]
            if txn_id in self._applied:
                continue  # idempotent no-op
            kind = row["kind"]
            amount = row["amount_cents"]
            currency = row.get("currency", acc.currency)
            if currency != acc.currency:
                raise ValueError(
                    f"row {txn_id} currency {currency} != loan currency {acc.currency}"
                )
            # delta is the row's signed effect on the balance. Repayment-like kinds
            # lower the balance; accrual/fee/import-debit kinds raise it.
            delta = self._import_delta(kind, amount)
            if acc.balance_cents + delta < 0:
                raise ValueError(f"row {txn_id} would drive balance negative")
            acc.balance_cents += delta
            acc.version += 1
            magnitude = delta if delta >= 0 else -delta
            if delta >= 0:
                legs = [
                    Leg(account="loan_receivable", debit_cents=magnitude),
                    Leg(account="interest_income", credit_cents=magnitude),
                ]
            else:
                legs = [
                    Leg(account="cash", debit_cents=magnitude),
                    Leg(account="loan_receivable", credit_cents=magnitude),
                ]
            self._record(Posting(txn_id, loan_id, kind, magnitude, legs,
                                 net_balance_effect=delta))

    @staticmethod
    def _import_delta(kind: str, amount: int) -> int:
        # Map a row kind to its signed balance effect. Repayment/payment/credit kinds
        # reduce the balance; everything else (accrual, fee, disbursement/debit) raises it.
        lowering = {"repayment", "payment", "credit", "settlement"}
        if kind in lowering:
            return -abs(amount)
        return abs(amount)
