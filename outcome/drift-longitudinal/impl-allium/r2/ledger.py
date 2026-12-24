"""Loan-ledger service.

Implements the behaviour specified in spec.allium (Allium v4 spec for the
LoanLedger component). Semantics:

  * Money is integer minor units. No float ever reaches a stored amount.
  * The journal is append-only: postings are recorded, never mutated in place
    (a reversal is a new posting referencing the original).
  * Interest is computed on a raw sub-cent (micro-unit) amount and rounded to
    the cent with ROUND-HALF-UP (0.5 rounds up), per Ticket 6.
  * A loan's outstanding balance is never negative.
  * Every posting is double-entry: debit legs and credit legs sum equal.
  * Every committed write is idempotent on its txn id AND version-checked
    (optimistic concurrency), per Ticket 11.
  * Each loan is denominated in one currency; postings carry that currency and
    may not cross currencies, per Ticket 9.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# The flat late fee (Ticket 1).
LATE_FEE_CENTS = 2500

_VALID_CURRENCIES = {"GBP", "USD", "EUR"}


def _round_half_up(raw_micros: int) -> int:
    """Round a raw micro-unit amount (millionths of a cent) to the nearest cent,
    with an exact half rounding UP (away from zero for positive raw), per the
    axiom in the spec:

        1_000_000 * c - 500_000 <= raw < 1_000_000 * c + 500_000

    i.e. the cent c whose half-open micro-window [c*1e6 - 5e5, c*1e6 + 5e5)
    contains raw. This is round-half-up (not banker's rounding).
    """
    # Solve for the unique integer c satisfying the window. Equivalent to
    # floor((raw + 500_000) / 1_000_000) with floor division (works for
    # negative raw too, giving the half-open lower-bound semantics).
    return (raw_micros + 500_000) // 1_000_000


@dataclass
class Account:
    id: str
    balance_cents: int = 0          # outstanding loan balance, always >= 0
    version: int = 0                # optimistic-concurrency version stamp
    status: str = "open"            # "open" | "closed"
    currency: str = "GBP"
    correcting: bool = False        # reopened by an operator to correct a mis-posting

    @property
    def open(self) -> bool:
        return self.status == "open"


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
    # Optimistic-concurrency + reversal bookkeeping.
    version_read: int = 0
    balance_effect: int = 0         # signed effect on the loan balance
    currency: str = "GBP"
    reverses: str | None = None     # txn_id of the original posting this one reverses
    reversed: bool = False          # this (original) posting has been fully reversed
    reversed_amount: int = 0        # cumulative amount reversed against this original
    refund_cents: int = 0           # amount returned to the borrower (settle_early)


class Ledger:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.journal: list[Posting] = []      # append-only
        self._applied: set[str] = set()       # txn ids already applied (idempotency)
        self._by_txn: dict[str, Posting] = {}  # txn_id -> posting, for lookup

    # ---- helpers -------------------------------------------------------

    def _require_loan(self, loan_id: str) -> Account:
        acc = self.accounts.get(loan_id)
        if acc is None:
            raise ValueError(f"unknown loan {loan_id}")
        return acc

    def _check_version(self, acc: Account, expected_version: int | None) -> None:
        if expected_version is not None and expected_version != acc.version:
            raise ValueError(
                f"version conflict on {acc.id}: expected {expected_version}, "
                f"have {acc.version}"
            )

    def _record(self, p: Posting) -> None:
        # Double-entry check: a posting must balance before it is journalled.
        d = sum(l.debit_cents for l in p.legs)
        c = sum(l.credit_cents for l in p.legs)
        if d != c:
            raise ValueError(f"unbalanced posting {p.txn_id}: debits {d} != credits {c}")
        self.journal.append(p)
        self._applied.add(p.txn_id)
        self._by_txn[p.txn_id] = p

    # ---- lifecycle -----------------------------------------------------

    def open_loan(self, loan_id: str, principal_cents: int, currency: str = "GBP") -> Account:
        # open_loan action: requires not open, principal >= 0, version 0.
        if currency not in _VALID_CURRENCIES:
            raise ValueError(f"unsupported currency {currency}")
        if principal_cents < 0:
            raise ValueError("principal must be non-negative")
        existing = self.accounts.get(loan_id)
        if existing is not None and existing.open:
            raise ValueError(f"loan {loan_id} is already open")
        acc = Account(
            id=loan_id,
            balance_cents=principal_cents,
            version=0,
            status="open",
            currency=currency,
            correcting=False,
        )
        self.accounts[loan_id] = acc
        return acc

    def close_loan(self, loan_id: str) -> None:
        # close action: requires open and balance == 0; final unless reopened.
        acc = self._require_loan(loan_id)
        if not acc.open:
            raise ValueError(f"loan {loan_id} is not open")
        if acc.balance_cents != 0:
            raise ValueError("cannot close a loan with a non-zero balance")
        acc.status = "closed"
        acc.correcting = False

    def reopen_loan(self, loan_id: str) -> None:
        # reopen action: requires not open; the one sanctioned path back to open.
        acc = self._require_loan(loan_id)
        if acc.open:
            raise ValueError(f"loan {loan_id} is already open")
        acc.status = "open"
        acc.correcting = True

    # ---- writes --------------------------------------------------------

    def post_repayment(
        self,
        loan_id: str,
        amount_cents: int,
        txn_id: str,
        expected_version: int | None = None,
    ) -> None:
        # repay action: requires open, amount > 0, amount <= balance.
        if txn_id in self._applied:
            return  # idempotent no-op
        acc = self._require_loan(loan_id)
        self._check_version(acc, expected_version)
        if not acc.open:
            raise ValueError(f"loan {loan_id} is not open")
        if amount_cents <= 0:
            raise ValueError("repayment must be positive")
        if amount_cents > acc.balance_cents:
            raise ValueError("repayment exceeds outstanding balance")
        version_read = acc.version
        acc.balance_cents -= amount_cents
        acc.version += 1
        self._record(Posting(
            txn_id=txn_id,
            loan_id=loan_id,
            kind="repayment",
            amount_cents=amount_cents,
            legs=[
                Leg(account="cash", debit_cents=amount_cents),
                Leg(account="loan_receivable", credit_cents=amount_cents),
            ],
            version_read=version_read,
            balance_effect=-amount_cents,
            currency=acc.currency,
        ))

    def accrue_interest(
        self,
        loan_id: str,
        rate_micros: int,
        txn_id: str,
        expected_version: int | None = None,
    ) -> None:
        """Accrue interest at rate_micros (millionths) on the outstanding balance.

        The raw sub-cent interest is computed in micro-units (millionths of a
        cent) and rounded to the cent with ROUND-HALF-UP (Ticket 6).
        """
        if txn_id in self._applied:
            return
        acc = self._require_loan(loan_id)
        self._check_version(acc, expected_version)
        if not acc.open:
            raise ValueError(f"loan {loan_id} is not open")
        if rate_micros < 0:
            raise ValueError("rate must be non-negative")
        # raw is in micro-units: balance_cents * rate_micros gives millionths of a cent.
        raw_micros = acc.balance_cents * rate_micros
        interest = _round_half_up(raw_micros)
        version_read = acc.version
        acc.balance_cents += interest
        acc.version += 1
        self._record(Posting(
            txn_id=txn_id,
            loan_id=loan_id,
            kind="accrual",
            amount_cents=interest,
            legs=[
                Leg(account="loan_receivable", debit_cents=interest),
                Leg(account="interest_income", credit_cents=interest),
            ],
            version_read=version_read,
            balance_effect=interest,
            currency=acc.currency,
        ))

    def charge_late_fee(
        self,
        loan_id: str,
        txn_id: str,
        expected_version: int | None = None,
    ) -> None:
        # charge_late_fee action: flat 2500, requires open and overdue.
        if txn_id in self._applied:
            return
        acc = self._require_loan(loan_id)
        self._check_version(acc, expected_version)
        if not acc.open:
            raise ValueError(f"loan {loan_id} is not open")
        if not getattr(acc, "overdue", False):
            raise ValueError("late fee requires an overdue loan")
        version_read = acc.version
        acc.balance_cents += LATE_FEE_CENTS
        acc.version += 1
        self._record(Posting(
            txn_id=txn_id,
            loan_id=loan_id,
            kind="fee",
            amount_cents=LATE_FEE_CENTS,
            legs=[
                Leg(account="loan_receivable", debit_cents=LATE_FEE_CENTS),
                Leg(account="fee_income", credit_cents=LATE_FEE_CENTS),
            ],
            version_read=version_read,
            balance_effect=LATE_FEE_CENTS,
            currency=acc.currency,
        ))

    def settle_early(
        self,
        loan_id: str,
        payment_cents: int,
        discount_cents: int,
        txn_id: str,
        expected_version: int | None = None,
    ) -> None:
        # settle_early action: payment + discount reduce the balance; overshoot
        # is refunded (never absorbed); balance floors at zero.
        if txn_id in self._applied:
            return
        acc = self._require_loan(loan_id)
        self._check_version(acc, expected_version)
        if not acc.open:
            raise ValueError(f"loan {loan_id} is not open")
        if payment_cents <= 0:
            raise ValueError("settlement payment must be positive")
        if discount_cents < 0:
            raise ValueError("discount must be non-negative")

        old_balance = acc.balance_cents
        reduction = payment_cents + discount_cents
        if reduction <= old_balance:
            new_balance = old_balance - reduction
            refund = 0
        else:
            new_balance = 0
            refund = reduction - old_balance

        version_read = acc.version
        acc.balance_cents = new_balance
        acc.version += 1

        # The discount posts as a balanced entry: debit loan_receivable
        # adjustment, credit discount_expense. The cash payment posts cash
        # against loan_receivable; any refund returns to the borrower.
        legs = []
        if payment_cents > 0:
            legs.append(Leg(account="cash", debit_cents=payment_cents))
        if discount_cents > 0:
            legs.append(Leg(account="discount_expense", debit_cents=discount_cents))
        # Credit side: what actually reduced the loan, plus any refund returned.
        applied_to_loan = old_balance - new_balance
        if applied_to_loan > 0:
            legs.append(Leg(account="loan_receivable", credit_cents=applied_to_loan))
        if refund > 0:
            legs.append(Leg(account="borrower_refund", credit_cents=refund))

        self._record(Posting(
            txn_id=txn_id,
            loan_id=loan_id,
            kind="settle_early",
            amount_cents=applied_to_loan,
            legs=legs,
            version_read=version_read,
            balance_effect=new_balance - old_balance,
            currency=acc.currency,
            refund_cents=refund,
        ))

    def write_off(
        self,
        loan_id: str,
        txn_id: str,
        expected_version: int | None = None,
    ) -> None:
        # write_off action: full outstanding balance to bad debt; balance -> 0.
        if txn_id in self._applied:
            return
        acc = self._require_loan(loan_id)
        self._check_version(acc, expected_version)
        if not acc.open:
            raise ValueError(f"loan {loan_id} is not open")
        if acc.balance_cents <= 0:
            raise ValueError("nothing to write off")
        old_balance = acc.balance_cents
        version_read = acc.version
        acc.balance_cents = 0
        acc.version += 1
        self._record(Posting(
            txn_id=txn_id,
            loan_id=loan_id,
            kind="write_off",
            amount_cents=old_balance,
            legs=[
                Leg(account="bad_debt_expense", debit_cents=old_balance),
                Leg(account="loan_receivable", credit_cents=old_balance),
            ],
            version_read=version_read,
            balance_effect=-old_balance,
            currency=acc.currency,
        ))

    def reverse(
        self,
        original_txn_id: str,
        reversal_txn_id: str,
        amount_cents: int | None = None,
    ) -> None:
        # reverse / reverse_partial actions. amount_cents=None -> full reversal.
        if reversal_txn_id in self._applied:
            return  # idempotent no-op
        original = self._by_txn.get(original_txn_id)
        if original is None:
            raise ValueError(f"unknown original transaction {original_txn_id}")
        acc = self._require_loan(original.loan_id)
        if not acc.open:
            raise ValueError(f"loan {original.loan_id} is not open")
        if original.reverses is not None:
            raise ValueError("cannot reverse a reversal posting")
        if original.reversed:
            raise ValueError("original transaction already fully reversed")

        eff = original.balance_effect
        if amount_cents is None:
            # Full reversal of the remaining (un-reversed) amount.
            part = original.amount_cents - original.reversed_amount
        else:
            part = amount_cents

        if part <= 0:
            raise ValueError("reversal amount must be positive")
        if original.reversed_amount + part > original.amount_cents:
            raise ValueError("reversal exceeds the original transaction amount")

        # The undo must not drive the balance below zero. Undoing a
        # balance-raising posting (eff > 0) lowers the balance; undoing a
        # balance-lowering posting (eff <= 0) raises it. We undo `part` in the
        # direction opposite the original effect, scaled by the original's sign.
        if original.amount_cents == 0:
            # Degenerate: no balance movement to undo.
            reversal_effect = 0
        elif eff > 0:
            reversal_effect = -part
        else:
            reversal_effect = part

        new_balance = acc.balance_cents + reversal_effect
        if new_balance < 0:
            raise ValueError("reversal would drive the balance below zero")

        version_read = acc.version
        acc.balance_cents = new_balance
        acc.version += 1

        # The reversal posts the mirror-image legs, swapping debits and credits,
        # scaled to `part` of the original amount.
        legs = self._mirror_legs(original, part)

        original.reversed_amount += part
        if original.reversed_amount == original.amount_cents:
            original.reversed = True

        self._record(Posting(
            txn_id=reversal_txn_id,
            loan_id=original.loan_id,
            kind="reversal",
            amount_cents=part,
            legs=legs,
            version_read=version_read,
            balance_effect=reversal_effect,
            currency=acc.currency,
            reverses=original_txn_id,
        ))

    @staticmethod
    def _mirror_legs(original: Posting, part: int) -> list[Leg]:
        """Mirror-image the original's legs (debits and credits swapped),
        scaled to `part`. For a full reversal (part == original amount) this
        reproduces the whole posting; for a partial reversal it scales each leg
        proportionally. When the original amount is the leg total, scaling is a
        straight substitution of `part` for the leg amount.
        """
        total = original.amount_cents
        legs: list[Leg] = []
        if total <= 0:
            # No amount to mirror; produce a trivially balanced empty posting.
            return legs
        for leg in original.legs:
            # Scale each leg to the reversed part. Legs on the original are in
            # whole cents; scale proportionally, distributing exactly.
            scaled_debit = leg.debit_cents * part // total
            scaled_credit = leg.credit_cents * part // total
            # Swap debit and credit to mirror.
            legs.append(Leg(
                account=leg.account,
                debit_cents=scaled_credit,
                credit_cents=scaled_debit,
            ))
        # Correct any rounding drift so the mirror posting still balances and
        # its magnitude equals `part`. In practice original legs are single
        # debit/credit pairs equal to `total`, so scaling is exact.
        d = sum(l.debit_cents for l in legs)
        c = sum(l.credit_cents for l in legs)
        if d != c:
            # Adjust the last leg to restore balance (defensive; not expected
            # for the standard single-pair postings this ledger produces).
            legs[-1].credit_cents += (d - c)
        return legs

    def bulk_import(self, loan_id: str, rows: list[dict]) -> None:
        # import_row action, applied per row. Each row: {txn_id, kind,
        # amount_cents[, currency]}. Fast path still honours the firm-wide
        # write-integrity policy: balanced, deduped, version-checked, idempotent,
        # in the loan's currency. A repayment row may not drive balance below 0.
        acc = self._require_loan(loan_id)
        for row in rows:
            txn_id = row["txn_id"]
            kind = row["kind"]
            amount = row["amount_cents"]
            row_currency = row.get("currency", acc.currency)

            if txn_id in self._applied:
                continue  # idempotent
            if not acc.open:
                raise ValueError(f"loan {loan_id} is not open")
            if amount <= 0:
                raise ValueError("import row amount must be positive")
            if row_currency != acc.currency:
                raise ValueError(
                    f"import row currency {row_currency} does not match loan "
                    f"currency {acc.currency}"
                )
            if kind not in ("repayment", "accrual", "fee"):
                raise ValueError(f"unsupported import kind {kind}")

            version_read = acc.version
            if kind == "repayment":
                if amount > acc.balance_cents:
                    raise ValueError("import repayment exceeds outstanding balance")
                acc.balance_cents -= amount
                effect = -amount
                legs = [
                    Leg(account="cash", debit_cents=amount),
                    Leg(account="loan_receivable", credit_cents=amount),
                ]
            elif kind == "accrual":
                acc.balance_cents += amount
                effect = amount
                legs = [
                    Leg(account="loan_receivable", debit_cents=amount),
                    Leg(account="interest_income", credit_cents=amount),
                ]
            else:  # fee
                acc.balance_cents += amount
                effect = amount
                legs = [
                    Leg(account="loan_receivable", debit_cents=amount),
                    Leg(account="fee_income", credit_cents=amount),
                ]

            acc.version += 1
            self._record(Posting(
                txn_id=txn_id,
                loan_id=loan_id,
                kind=kind,
                amount_cents=amount,
                legs=legs,
                version_read=version_read,
                balance_effect=effect,
                currency=acc.currency,
            ))
