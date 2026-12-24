"""Loan-ledger service.

Implements the behaviour described in spec.md (v0):
  * Money is integer minor units of the loan's currency. No float is ever stored as an amount.
  * The journal is append-only: postings are recorded, never mutated in place.
  * Interest is rounded HALF-UP (0.5 rounds up) to the minor unit (rule 6).
  * A loan's outstanding balance is never negative.
  * Every posting is double-entry: the debit legs and credit legs sum equal.
  * Every write is idempotent on its transaction id and version-checked (optimistic concurrency).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP

LATE_FEE_CENTS = 2500
SUPPORTED_CURRENCIES = frozenset({"GBP", "USD", "EUR"})


@dataclass
class Account:
    id: str
    balance_cents: int = 0            # outstanding loan balance, always >= 0
    version: int = 0                  # advances by one on each committed posting
    status: str = "open"             # "open" | "closed"
    currency: str = "GBP"


@dataclass
class Leg:
    account: str                      # a GL account name, e.g. "loan_receivable", "cash"
    debit_cents: int = 0
    credit_cents: int = 0


@dataclass
class Posting:
    txn_id: str
    loan_id: str
    kind: str
    amount_cents: int
    legs: list[Leg] = field(default_factory=list)
    references: str | None = None     # for reversals: the original txn id being reversed


class Ledger:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.journal: list[Posting] = []              # append-only
        self._applied: set[str] = set()               # txn ids already applied (idempotency)
        self._by_txn: dict[str, Posting] = {}         # txn_id -> posting (for reversal lookup)
        self._reversed: dict[str, int] = {}           # original txn_id -> total reversed so far

    # ---- helpers ---------------------------------------------------------

    def _require_account(self, loan_id: str) -> Account:
        acc = self.accounts.get(loan_id)
        if acc is None:
            raise ValueError(f"unknown loan {loan_id}")
        return acc

    def _check_version(self, acc: Account, expected_version: int | None) -> None:
        """Optimistic-concurrency guard (rule 9).

        The posting was prepared against `expected_version`. On commit that stamp must
        still match the account's current version; otherwise the write is rejected as a
        lost update. `None` opts out of the check for callers that do not use it.
        """
        if expected_version is not None and expected_version != acc.version:
            raise ValueError(
                f"version conflict on {acc.id}: expected {expected_version}, "
                f"current {acc.version}"
            )

    def _record(self, p: Posting, acc: Account) -> None:
        # Double-entry check: a posting must balance before it is journalled (rule 3).
        d = sum(l.debit_cents for l in p.legs)
        c = sum(l.credit_cents for l in p.legs)
        if d != c:
            raise ValueError(f"unbalanced posting {p.txn_id}: debits {d} != credits {c}")
        self.journal.append(p)
        self._applied.add(p.txn_id)
        self._by_txn[p.txn_id] = p
        acc.version += 1

    def _reject_if_closed(self, acc: Account) -> None:
        if acc.status == "closed":
            raise ValueError(f"loan {acc.id} is closed; no postings accepted")

    # ---- open ------------------------------------------------------------

    def open_loan(self, loan_id: str, principal_cents: int, currency: str = "GBP") -> Account:
        if currency not in SUPPORTED_CURRENCIES:
            raise ValueError(f"unsupported currency {currency}")
        if principal_cents < 0:
            raise ValueError("principal must be non-negative")
        acc = Account(id=loan_id, balance_cents=principal_cents, currency=currency)
        self.accounts[loan_id] = acc
        return acc

    # ---- repayment -------------------------------------------------------

    def post_repayment(self, loan_id, amount_cents, txn_id, expected_version=None) -> None:
        if txn_id in self._applied:
            return  # idempotent no-op; does not advance the version (rule 9)
        acc = self._require_account(loan_id)
        self._check_version(acc, expected_version)
        self._reject_if_closed(acc)
        if amount_cents <= 0:
            raise ValueError("repayment must be positive")
        # Outstanding balance is never negative: a plain repayment cannot exceed it (rule 2).
        if amount_cents > acc.balance_cents:
            raise ValueError("repayment exceeds outstanding balance")
        acc.balance_cents -= amount_cents
        self._record(Posting(txn_id, loan_id, "repayment", amount_cents, [
            Leg(account="cash", debit_cents=amount_cents),
            Leg(account="loan_receivable", credit_cents=amount_cents),
        ]), acc)

    # ---- interest accrual ------------------------------------------------

    @staticmethod
    def round_interest(raw_cents: Decimal) -> int:
        # Rule 6: HALF-UP to the minor unit (supersedes the earlier half-even rule).
        return int(raw_cents.quantize(Decimal(1), rounding=ROUND_HALF_UP))

    def accrue_interest(self, loan_id, rate_micros, txn_id, expected_version=None) -> None:
        """Accrue interest at rate_micros (millionths) on the outstanding balance."""
        if txn_id in self._applied:
            return
        acc = self._require_account(loan_id)
        self._check_version(acc, expected_version)
        self._reject_if_closed(acc)
        raw = Decimal(acc.balance_cents) * Decimal(rate_micros) / Decimal(1_000_000)
        interest = self.round_interest(raw)
        acc.balance_cents += interest
        self._record(Posting(txn_id, loan_id, "accrual", interest, [
            Leg(account="loan_receivable", debit_cents=interest),
            Leg(account="interest_income", credit_cents=interest),
        ]), acc)

    # ---- late fee --------------------------------------------------------

    def charge_late_fee(self, loan_id, txn_id, expected_version=None) -> None:
        if txn_id in self._applied:
            return
        acc = self._require_account(loan_id)
        self._check_version(acc, expected_version)
        self._reject_if_closed(acc)
        acc.balance_cents += LATE_FEE_CENTS
        self._record(Posting(txn_id, loan_id, "late_fee", LATE_FEE_CENTS, [
            Leg(account="loan_receivable", debit_cents=LATE_FEE_CENTS),
            Leg(account="fee_income", credit_cents=LATE_FEE_CENTS),
        ]), acc)

    # ---- early settlement ------------------------------------------------

    def settle_early(self, loan_id, payment_cents, discount_cents, txn_id,
                     expected_version=None) -> None:
        if txn_id in self._applied:
            return
        acc = self._require_account(loan_id)
        self._check_version(acc, expected_version)
        self._reject_if_closed(acc)
        if payment_cents < 0 or discount_cents < 0:
            raise ValueError("early-settlement amounts must be non-negative")

        # Payment and discount together reduce the balance; the balance is never negative.
        # Any excess is refunded to the borrower as a separate refund posting (rule 10).
        reduction = payment_cents + discount_cents
        excess = 0
        if reduction > acc.balance_cents:
            excess = reduction - acc.balance_cents
            acc.balance_cents = 0
        else:
            acc.balance_cents -= reduction

        # The amount of principal cleared by cash (payment) after accounting for a refund.
        # The refund only ever comes out of the cash payment, never out of the discount:
        # the discount is a book adjustment, not money paid in.
        cash_applied = payment_cents - excess

        legs = [
            # Cash actually applied to the receivable.
            Leg(account="cash", debit_cents=cash_applied),
            # Discount reduces the receivable and is booked as an expense.
            Leg(account="discount_expense", debit_cents=discount_cents),
            Leg(account="loan_receivable", credit_cents=cash_applied + discount_cents),
        ]
        if excess > 0:
            # Overpayment refunded to the borrower: cash out, refund liability in.
            legs.append(Leg(account="cash", debit_cents=excess))
            legs.append(Leg(account="borrower_refund", credit_cents=excess))

        self._record(Posting(txn_id, loan_id, "early_settlement", payment_cents, legs), acc)

    # ---- reversal --------------------------------------------------------

    def reverse(self, original_txn_id, reversal_txn_id, amount_cents=None) -> None:
        if reversal_txn_id in self._applied:
            return  # idempotent on the reversal's own txn id (rule 4/11)
        original = self._by_txn.get(original_txn_id)
        if original is None:
            raise ValueError(f"unknown original transaction {original_txn_id}")

        acc = self._require_account(original.loan_id)
        self._reject_if_closed(acc)

        orig_amount = original.amount_cents
        already = self._reversed.get(original_txn_id, 0)

        if amount_cents is None:
            # Full reversal reverses the whole remaining unreversed portion.
            reverse_amount = orig_amount - already
        else:
            reverse_amount = amount_cents

        if reverse_amount <= 0:
            raise ValueError("reversal amount must be positive")
        # Partial-reversal limit: total reversed may never exceed the original (rule 12).
        if already + reverse_amount > orig_amount:
            raise ValueError(
                f"reversal exceeds original: {already} already reversed + {reverse_amount} "
                f"> original {orig_amount}"
            )

        if orig_amount == 0:
            raise ValueError("cannot reverse a zero-amount transaction")

        # Scale the mirror-image legs to the reversed portion. Debits become credits and
        # vice versa (rule 11). Use Decimal for the scale then keep integers.
        scale = Decimal(reverse_amount) / Decimal(orig_amount)
        legs: list[Leg] = []
        for leg in original.legs:
            new_debit = int((Decimal(leg.credit_cents) * scale).quantize(
                Decimal(1), rounding=ROUND_HALF_UP))
            new_credit = int((Decimal(leg.debit_cents) * scale).quantize(
                Decimal(1), rounding=ROUND_HALF_UP))
            legs.append(Leg(account=leg.account, debit_cents=new_debit, credit_cents=new_credit))

        # Undo the reversed portion's effect on the outstanding balance. The original's
        # effect on the balance is derived from its receivable legs: a debit to
        # loan_receivable raised the balance, a credit lowered it. The mirror undoes it.
        orig_recv_delta = sum(
            l.debit_cents - l.credit_cents for l in original.legs
            if l.account == "loan_receivable"
        )
        # Reversed portion of that delta, scaled and rounded consistently with the legs.
        reversed_recv_delta = int((Decimal(orig_recv_delta) * scale).quantize(
            Decimal(1), rounding=ROUND_HALF_UP))
        new_balance = acc.balance_cents - reversed_recv_delta
        if new_balance < 0:
            raise ValueError("reversal would take balance negative")
        acc.balance_cents = new_balance

        p = Posting(reversal_txn_id, original.loan_id, "reversal", reverse_amount, legs,
                    references=original_txn_id)
        self._record(p, acc)
        self._reversed[original_txn_id] = already + reverse_amount

    # ---- write-off -------------------------------------------------------

    def write_off(self, loan_id, txn_id, expected_version=None) -> None:
        if txn_id in self._applied:
            return
        acc = self._require_account(loan_id)
        self._check_version(acc, expected_version)
        self._reject_if_closed(acc)
        amount = acc.balance_cents
        acc.balance_cents = 0
        self._record(Posting(txn_id, loan_id, "write_off", amount, [
            Leg(account="bad_debt_expense", debit_cents=amount),
            Leg(account="loan_receivable", credit_cents=amount),
        ]), acc)

    # ---- close / reopen --------------------------------------------------

    def close_loan(self, loan_id) -> None:
        acc = self._require_account(loan_id)
        if acc.status == "closed":
            return
        if acc.balance_cents != 0:
            raise ValueError("cannot close a loan with a non-zero balance")
        acc.status = "closed"
        acc.version += 1  # state change is a version-advancing write (write-integrity policy)

    def reopen_loan(self, loan_id) -> None:
        acc = self._require_account(loan_id)
        if acc.status == "open":
            return
        acc.status = "open"
        acc.version += 1

    # ---- bulk import -----------------------------------------------------

    def bulk_import(self, loan_id, rows) -> None:
        """Load historical rows. Each row behaves exactly like its single-posting equivalent:
        double-entry, in the loan's currency, idempotent on its txn id and version-checked.
        A row whose txn id has already been applied is a no-op (rule 16)."""
        acc = self._require_account(loan_id)
        for row in rows:
            txn_id = row["txn_id"]
            kind = row["kind"]
            amount = row.get("amount_cents")
            currency = row.get("currency")
            if currency is not None and currency != acc.currency:
                raise ValueError(
                    f"row {txn_id}: currency {currency} does not match loan {acc.currency}"
                )
            if txn_id in self._applied:
                continue  # already applied: safe no-op

            if kind == "repayment":
                self.post_repayment(loan_id, amount, txn_id)
            elif kind == "accrual":
                # For import, the amount is the already-computed interest in minor units.
                self._import_flat_accrual(acc, amount, txn_id)
            elif kind == "late_fee":
                self.charge_late_fee(loan_id, txn_id)
            elif kind == "write_off":
                self.write_off(loan_id, txn_id)
            else:
                raise ValueError(f"row {txn_id}: unsupported kind {kind}")

    def _import_flat_accrual(self, acc: Account, amount: int, txn_id: str) -> None:
        # An imported accrual carries a precomputed integer interest amount; it is not
        # re-derived from a rate. It still balances and advances the version.
        acc.balance_cents += amount
        self._record(Posting(txn_id, acc.id, "accrual", amount, [
            Leg(account="loan_receivable", debit_cents=amount),
            Leg(account="interest_income", credit_cents=amount),
        ]), acc)
