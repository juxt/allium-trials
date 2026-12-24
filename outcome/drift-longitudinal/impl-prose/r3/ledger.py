"""Loan-ledger service.

Implements the loan-ledger specification: double-entry, append-only journal, integer
minor units, non-negative balance, idempotency on txn id, optimistic concurrency via a
per-account version stamp, multi-currency, and the operation set (repayment, interest
accrual, late fee, early settlement with refund, full/partial reversal, close/reopen,
write-off, bulk import).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP

VALID_CURRENCIES = {"GBP", "USD", "EUR"}
LATE_FEE_MINOR = 2500


@dataclass
class Account:
    id: str
    balance_cents: int = 0  # outstanding loan balance, always >= 0
    version: int = 0        # monotonically increasing, for optimistic concurrency
    status: str = "open"    # "open" | "closed"
    currency: str = "GBP"


@dataclass
class Leg:
    account: str   # a GL account name, e.g. "loan_receivable", "cash", "interest_income"
    debit_cents: int = 0
    credit_cents: int = 0


@dataclass
class Posting:
    txn_id: str
    loan_id: str
    kind: str
    amount_cents: int
    legs: list[Leg] = field(default_factory=list)


class Ledger:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.journal: list[Posting] = []      # append-only
        self._applied: set[str] = set()       # txn ids already applied (idempotency)
        # Track how much of each original txn has been reversed, to cap total reversals.
        self._reversed_totals: dict[str, int] = {}

    # ---- helpers ---------------------------------------------------------------

    def _get(self, loan_id: str) -> Account:
        acc = self.accounts.get(loan_id)
        if acc is None:
            raise ValueError(f"unknown loan {loan_id}")
        return acc

    def _check_version(self, acc: Account, expected_version) -> None:
        # Version-checked: a committed posting must have read the current version.
        if expected_version is not None and expected_version != acc.version:
            raise ValueError(
                f"version conflict on {acc.id}: expected {expected_version}, "
                f"actual {acc.version}"
            )

    def _require_open(self, acc: Account) -> None:
        if acc.status != "open":
            raise ValueError(f"loan {acc.id} is closed; no posting may be committed")

    def _record(self, p: Posting) -> None:
        # Double-entry check: a posting must balance before it is journalled.
        d = sum(l.debit_cents for l in p.legs)
        c = sum(l.credit_cents for l in p.legs)
        if d != c:
            raise ValueError(f"unbalanced posting {p.txn_id}: debits {d} != credits {c}")
        self.journal.append(p)
        self._applied.add(p.txn_id)

    def _commit(self, acc: Account, p: Posting) -> None:
        """Record a posting and advance the account version (one write path)."""
        self._record(p)
        acc.version += 1

    def _find_posting(self, txn_id: str) -> Posting:
        for p in self.journal:
            if p.txn_id == txn_id:
                return p
        raise ValueError(f"unknown transaction {txn_id}")

    # ---- lifecycle -------------------------------------------------------------

    def open_loan(self, loan_id: str, principal_cents: int, currency: str = "GBP") -> Account:
        if currency not in VALID_CURRENCIES:
            raise ValueError(f"unsupported currency {currency}")
        if principal_cents < 0:
            raise ValueError("principal must be non-negative")
        acc = Account(id=loan_id, balance_cents=principal_cents, currency=currency)
        self.accounts[loan_id] = acc
        return acc

    def close_loan(self, loan_id: str) -> None:
        acc = self._get(loan_id)
        if acc.balance_cents != 0:
            raise ValueError("cannot close a loan with a non-zero balance")
        acc.status = "closed"

    def reopen_loan(self, loan_id: str) -> None:
        acc = self._get(loan_id)
        if acc.status != "closed":
            raise ValueError("only a closed loan may be reopened")
        acc.status = "open"

    # ---- operations ------------------------------------------------------------

    def post_repayment(self, loan_id: str, amount_cents: int, txn_id: str,
                       expected_version=None) -> None:
        if txn_id in self._applied:
            return  # idempotent no-op
        acc = self._get(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        if amount_cents <= 0:
            raise ValueError("repayment must be positive")
        # Outstanding balance is never negative: a repayment cannot exceed the balance.
        if amount_cents > acc.balance_cents:
            raise ValueError("repayment exceeds outstanding balance")
        acc.balance_cents -= amount_cents
        self._commit(acc, Posting(txn_id, loan_id, "repayment", amount_cents, [
            Leg(account="cash", debit_cents=amount_cents),
            Leg(account="loan_receivable", credit_cents=amount_cents),
        ]))

    @staticmethod
    def round_interest(raw_cents: Decimal) -> int:
        # Spec rule: HALF-UP (0.5 rounds up) to the minor unit, for regulatory reporting.
        return int(raw_cents.quantize(Decimal(1), rounding=ROUND_HALF_UP))

    def accrue_interest(self, loan_id: str, rate_micros: int, txn_id: str,
                        expected_version=None) -> None:
        """Accrue interest at rate_micros (millionths) on the outstanding balance."""
        if txn_id in self._applied:
            return
        acc = self._get(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        raw = Decimal(acc.balance_cents) * Decimal(rate_micros) / Decimal(1_000_000)
        interest = self.round_interest(raw)
        acc.balance_cents += interest
        self._commit(acc, Posting(txn_id, loan_id, "accrual", interest, [
            Leg(account="loan_receivable", debit_cents=interest),
            Leg(account="interest_income", credit_cents=interest),
        ]))

    def charge_late_fee(self, loan_id: str, txn_id: str, expected_version=None) -> None:
        if txn_id in self._applied:
            return
        acc = self._get(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        fee = LATE_FEE_MINOR
        acc.balance_cents += fee
        self._commit(acc, Posting(txn_id, loan_id, "late_fee", fee, [
            Leg(account="loan_receivable", debit_cents=fee),
            Leg(account="fee_income", credit_cents=fee),
        ]))

    def settle_early(self, loan_id: str, payment_cents: int, discount_cents: int,
                     txn_id: str, expected_version=None) -> None:
        if txn_id in self._applied:
            return
        acc = self._get(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        if payment_cents <= 0:
            raise ValueError("settlement payment must be positive")
        if discount_cents < 0:
            raise ValueError("settlement discount must be non-negative")

        legs = [
            # Payment leg.
            Leg(account="cash", debit_cents=payment_cents),
            Leg(account="loan_receivable", credit_cents=payment_cents),
        ]
        if discount_cents > 0:
            # Discount reduces the balance: debit loan_receivable adjustment, credit
            # discount_expense.
            legs.append(Leg(account="loan_receivable", debit_cents=discount_cents))
            legs.append(Leg(account="discount_expense", credit_cents=discount_cents))

        reduction = payment_cents + discount_cents
        refund = 0
        if reduction > acc.balance_cents:
            # Balance goes to zero; the excess is refunded to the borrower, never absorbed.
            refund = reduction - acc.balance_cents
            acc.balance_cents = 0
        else:
            acc.balance_cents -= reduction

        if refund > 0:
            # Refund posting: a credit to cash against the borrower. Balanced by a debit
            # to borrower_refund.
            legs.append(Leg(account="borrower_refund", debit_cents=refund))
            legs.append(Leg(account="cash", credit_cents=refund))

        self._commit(acc, Posting(txn_id, loan_id, "settle_early", payment_cents, legs))

    def reverse(self, original_txn_id: str, reversal_txn_id: str,
                amount_cents=None) -> None:
        if reversal_txn_id in self._applied:
            return  # idempotent no-op on the reversal's own txn id
        original = self._find_posting(original_txn_id)
        acc = self._get(original.loan_id)
        self._require_open(acc)

        orig_amount = original.amount_cents
        already = self._reversed_totals.get(original_txn_id, 0)
        remaining = orig_amount - already
        if remaining <= 0:
            raise ValueError(f"transaction {original_txn_id} is already fully reversed")

        portion = orig_amount if amount_cents is None else amount_cents
        if portion <= 0:
            raise ValueError("reversal amount must be positive")
        if portion > remaining:
            raise ValueError("reversal exceeds the un-reversed portion of the transaction")

        # Scale the original legs to the reversed portion and mirror them (swap debit/credit).
        if orig_amount == 0:
            scaled_legs = [
                Leg(account=l.account, debit_cents=l.credit_cents,
                    credit_cents=l.debit_cents)
                for l in original.legs
            ]
        else:
            scaled_legs = []
            for l in original.legs:
                d = l.debit_cents * portion // orig_amount
                c = l.credit_cents * portion // orig_amount
                # Mirror: original debit becomes credit and vice versa.
                scaled_legs.append(Leg(account=l.account, debit_cents=c, credit_cents=d))

        # Undo the original posting's effect on the outstanding balance, for this portion.
        # The balance delta of the original is (debit to loan_receivable - credit to
        # loan_receivable). Reversing negates it.
        orig_balance_delta = self._balance_delta(original.legs)
        if orig_amount == 0:
            portion_delta = orig_balance_delta
        else:
            portion_delta = orig_balance_delta * portion // orig_amount
        new_balance = acc.balance_cents - portion_delta
        if new_balance < 0:
            raise ValueError("reversal would drive the balance negative")
        acc.balance_cents = new_balance

        self._reversed_totals[original_txn_id] = already + portion
        self._commit(acc, Posting(reversal_txn_id, original.loan_id, "reversal", portion,
                                  scaled_legs))

    @staticmethod
    def _balance_delta(legs: list[Leg]) -> int:
        """Effect of a posting on the outstanding (loan_receivable) balance.

        A debit to loan_receivable increases the balance; a credit reduces it.
        """
        delta = 0
        for l in legs:
            if l.account == "loan_receivable":
                delta += l.debit_cents - l.credit_cents
        return delta

    def write_off(self, loan_id: str, txn_id: str, expected_version=None) -> None:
        if txn_id in self._applied:
            return
        acc = self._get(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        remaining = acc.balance_cents
        acc.balance_cents = 0
        self._commit(acc, Posting(txn_id, loan_id, "write_off", remaining, [
            Leg(account="bad_debt_expense", debit_cents=remaining),
            Leg(account="loan_receivable", credit_cents=remaining),
        ]))

    def bulk_import(self, loan_id: str, rows: list[dict]) -> None:
        acc = self._get(loan_id)
        for row in rows:
            txn_id = row["txn_id"]
            kind = row["kind"]
            amount = row.get("amount_cents", 0)
            currency = row.get("currency")

            if txn_id in self._applied:
                continue  # idempotent no-op on already-applied rows

            # A row targeting a closed loan is rejected.
            self._require_open(acc)

            # Currency must match the loan's currency.
            if currency is not None and currency != acc.currency:
                raise ValueError(
                    f"row {txn_id} currency {currency} does not match loan currency "
                    f"{acc.currency}"
                )

            if kind == "repayment":
                self.post_repayment(loan_id, amount, txn_id)
            elif kind == "accrual":
                # Bulk accrual rows carry a resolved interest amount rather than a rate.
                acc.balance_cents += amount
                self._commit(acc, Posting(txn_id, loan_id, "accrual", amount, [
                    Leg(account="loan_receivable", debit_cents=amount),
                    Leg(account="interest_income", credit_cents=amount),
                ]))
            elif kind == "late_fee":
                self.charge_late_fee(loan_id, txn_id)
            elif kind == "write_off":
                self.write_off(loan_id, txn_id)
            else:
                raise ValueError(f"unknown import kind {kind} in row {txn_id}")
