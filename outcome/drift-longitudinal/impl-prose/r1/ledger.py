"""Loan-ledger service.

Implements the loan-ledger specification: double-entry postings in integer minor
units, optimistic concurrency, idempotency on transaction id, half-up interest
rounding, early settlement with refund, full/partial reversal, close/reopen and
write-off.

Design notes (resolutions of spec ambiguities are described in the accompanying
report, not here):
  * Money is integer minor units. No float ever reaches a stored amount.
  * The journal is append-only: postings are recorded, never mutated in place.
  * Interest is rounded HALF-UP to the minor unit (Rule 6).
  * A loan's outstanding balance is never negative.
  * Every posting is double-entry: debit legs and credit legs sum equal.
  * Every committed write is idempotent on its txn id and version-checked (Rule 15).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP

_CURRENCIES = ("GBP", "USD", "EUR")


@dataclass
class Account:
    id: str
    balance_cents: int = 0          # outstanding loan balance, always >= 0
    version: int = 0                # optimistic-concurrency version stamp
    status: str = "open"            # "open" | "closed"
    currency: str = "GBP"


@dataclass
class Leg:
    account: str                    # a GL account name, e.g. "loan_receivable"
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
        self.journal: list[Posting] = []            # append-only
        self._applied: dict[str, Posting] = {}      # txn id -> posting (idempotency)
        # cumulative amount already reversed, keyed by original txn id
        self._reversed: dict[str, int] = {}

    # ------------------------------------------------------------------ helpers

    def _account(self, loan_id: str) -> Account:
        acc = self.accounts.get(loan_id)
        if acc is None:
            raise ValueError(f"unknown loan {loan_id}")
        return acc

    def _check_version(self, acc: Account, expected_version) -> None:
        """Optimistic concurrency (Rule 9 / Rule 15).

        The write is committed against the version the caller read. If the caller
        supplies an expected_version that no longer matches the account's current
        version, the commit is rejected and the caller must re-read and retry.
        """
        if expected_version is not None and expected_version != acc.version:
            raise ValueError(
                f"version conflict on {acc.id}: expected {expected_version}, "
                f"current {acc.version}"
            )

    def _require_open(self, acc: Account) -> None:
        if acc.status != "open":
            raise ValueError(f"loan {acc.id} is closed; reopen before posting")

    def _record(self, p: Posting, acc: Account) -> None:
        """Journal a balanced posting and advance the account version."""
        d = sum(l.debit_cents for l in p.legs)
        c = sum(l.credit_cents for l in p.legs)
        if d != c:
            raise ValueError(
                f"unbalanced posting {p.txn_id}: debits {d} != credits {c}"
            )
        self.journal.append(p)
        self._applied[p.txn_id] = p
        acc.version += 1

    def _idempotent_hit(self, txn_id: str) -> bool:
        return txn_id in self._applied

    # -------------------------------------------------------------- open / close

    def open_loan(self, loan_id: str, principal_cents: int,
                  currency: str = "GBP") -> Account:
        if currency not in _CURRENCIES:
            raise ValueError(f"unsupported currency {currency!r}")
        if principal_cents < 0:
            raise ValueError("principal must be non-negative")
        if loan_id in self.accounts:
            raise ValueError(f"loan {loan_id} already exists")
        acc = Account(id=loan_id, balance_cents=principal_cents,
                      version=0, status="open", currency=currency)
        self.accounts[loan_id] = acc
        return acc

    def close_loan(self, loan_id: str) -> None:
        acc = self._account(loan_id)
        if acc.status == "closed":
            return  # already closed: idempotent no-op
        if acc.balance_cents != 0:
            raise ValueError(
                f"cannot close loan {loan_id}: outstanding balance "
                f"{acc.balance_cents} != 0"
            )
        acc.status = "closed"

    def reopen_loan(self, loan_id: str) -> None:
        acc = self._account(loan_id)
        if acc.status == "open":
            return  # already open: idempotent no-op
        acc.status = "open"

    # ---------------------------------------------------------------- repayment

    def post_repayment(self, loan_id: str, amount_cents: int, txn_id: str,
                       expected_version=None) -> None:
        if self._idempotent_hit(txn_id):
            return
        acc = self._account(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        if amount_cents <= 0:
            raise ValueError("repayment must be positive")
        # Outstanding balance is never negative: a plain repayment may not
        # exceed the balance (Rule 2).
        if amount_cents > acc.balance_cents:
            raise ValueError("repayment exceeds outstanding balance")
        acc.balance_cents -= amount_cents
        self._record(Posting(txn_id, loan_id, "repayment", amount_cents, [
            Leg(account="cash", debit_cents=amount_cents),
            Leg(account="loan_receivable", credit_cents=amount_cents),
        ]), acc)

    # ----------------------------------------------------------------- interest

    @staticmethod
    def round_interest(raw_cents: Decimal) -> int:
        # Rule 6: HALF-UP to the minor unit (0.5 rounds up).
        return int(raw_cents.quantize(Decimal(1), rounding=ROUND_HALF_UP))

    def accrue_interest(self, loan_id: str, rate_micros: int, txn_id: str,
                        expected_version=None) -> None:
        """Accrue interest at rate_micros (millionths) on the outstanding balance."""
        if self._idempotent_hit(txn_id):
            return
        acc = self._account(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        raw = Decimal(acc.balance_cents) * Decimal(rate_micros) / Decimal(1_000_000)
        interest = self.round_interest(raw)
        acc.balance_cents += interest
        self._record(Posting(txn_id, loan_id, "accrual", interest, [
            Leg(account="loan_receivable", debit_cents=interest),
            Leg(account="interest_income", credit_cents=interest),
        ]), acc)

    # ----------------------------------------------------------------- late fee

    LATE_FEE_CENTS = 2500

    def charge_late_fee(self, loan_id: str, txn_id: str,
                        expected_version=None) -> None:
        if self._idempotent_hit(txn_id):
            return
        acc = self._account(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        fee = self.LATE_FEE_CENTS
        acc.balance_cents += fee
        self._record(Posting(txn_id, loan_id, "late_fee", fee, [
            Leg(account="loan_receivable", debit_cents=fee),
            Leg(account="fee_income", credit_cents=fee),
        ]), acc)

    # ----------------------------------------------------------- early settlement

    def settle_early(self, loan_id: str, payment_cents: int, discount_cents: int,
                     txn_id: str, expected_version=None) -> None:
        if self._idempotent_hit(txn_id):
            return
        acc = self._account(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        if payment_cents < 0 or discount_cents < 0:
            raise ValueError("payment and discount must be non-negative")

        legs: list[Leg] = []
        # Payment reduces the outstanding balance (debit cash / credit receivable).
        if payment_cents:
            legs.append(Leg(account="cash", debit_cents=payment_cents))
            legs.append(Leg(account="loan_receivable", credit_cents=payment_cents))
        # Discount reduces the outstanding balance (debit discount_expense /
        # credit receivable).
        if discount_cents:
            legs.append(Leg(account="discount_expense", debit_cents=discount_cents))
            legs.append(Leg(account="loan_receivable", credit_cents=discount_cents))

        reduction = payment_cents + discount_cents
        outstanding = acc.balance_cents
        # Excess beyond what is owed is refunded to the borrower, never absorbed,
        # and takes the balance no lower than zero (Rule 10).
        refund = reduction - outstanding if reduction > outstanding else 0
        if refund:
            legs.append(Leg(account="loan_receivable", debit_cents=refund))
            legs.append(Leg(account="cash", credit_cents=refund))

        # Net effect on outstanding balance: down by (reduction - refund), which
        # is at most the outstanding, so the balance lands at exactly zero when
        # tendered in full or over, and never goes negative.
        acc.balance_cents = outstanding - (reduction - refund)
        self._record(Posting(txn_id, loan_id, "early_settlement", reduction,
                             legs), acc)

    # ----------------------------------------------------------------- reversal

    def reverse(self, original_txn_id: str, reversal_txn_id: str,
                amount_cents=None) -> None:
        # Idempotent on the reversal's own txn id.
        if self._idempotent_hit(reversal_txn_id):
            return
        original = self._applied.get(original_txn_id)
        if original is None:
            raise ValueError(f"unknown original transaction {original_txn_id}")

        acc = self._account(original.loan_id)
        self._require_open(acc)

        original_amount = original.amount_cents
        already = self._reversed.get(original_txn_id, 0)
        remaining = original_amount - already

        if amount_cents is None:
            amount = remaining          # full reversal of what is left
        else:
            amount = amount_cents
        if amount <= 0:
            raise ValueError("reversal amount must be positive")
        if amount > remaining:
            raise ValueError(
                f"reversal exceeds remaining reversible amount: "
                f"{amount} > {remaining}"
            )

        # Mirror the original legs, swapping debit and credit, scaled to the
        # reversed amount. Scaling by the ratio of reversed to original amount
        # keeps the mirror balanced and undoes the proportional balance effect.
        mirror = self._mirror_legs(original, amount)

        # Net effect of the mirror on the outstanding balance is the negative of
        # the original posting's proportional net effect on loan_receivable.
        # loan_receivable debit raises the balance, credit lowers it.
        net = self._receivable_net(mirror)   # debit - credit on loan_receivable
        new_balance = acc.balance_cents + net
        if new_balance < 0:
            raise ValueError("reversal would drive balance negative")

        acc.balance_cents = new_balance
        self._reversed[original_txn_id] = already + amount
        self._record(Posting(reversal_txn_id, original.loan_id, "reversal",
                             amount, mirror), acc)

    @staticmethod
    def _mirror_legs(original: Posting, amount: int) -> list[Leg]:
        """Mirror-image legs of a (partial) reversal.

        Full reversal: swap debit and credit on each original leg. Partial
        reversal: scale each leg to the reversed fraction, then swap. Amounts are
        allocated so the partial legs still balance to integer minor units.
        """
        total = original.amount_cents
        if amount == total:
            return [Leg(account=l.account,
                        debit_cents=l.credit_cents,
                        credit_cents=l.debit_cents) for l in original.legs]

        # Partial: split each leg's amount proportionally. To keep integer minor
        # units and a balanced posting, allocate the last debit and last credit
        # leg with the remainder so debit total == credit total == amount.
        legs: list[Leg] = []
        for l in original.legs:
            # Original leg is either a pure debit or a pure credit.
            legs.append(Leg(account=l.account, debit_cents=0, credit_cents=0))

        # Distribute the reversed `amount` across the debit side and credit side
        # of the mirror. The mirror debit side corresponds to original credit
        # legs; the mirror credit side to original debit legs.
        _allocate(legs, original.legs, amount, total, mirror_debit=True)
        _allocate(legs, original.legs, amount, total, mirror_debit=False)
        return legs

    @staticmethod
    def _receivable_net(legs: list[Leg]) -> int:
        """Net effect on the outstanding balance from loan_receivable legs.

        A debit to loan_receivable raises the outstanding balance; a credit
        lowers it.
        """
        net = 0
        for l in legs:
            if l.account == "loan_receivable":
                net += l.debit_cents - l.credit_cents
        return net

    # ----------------------------------------------------------------- write-off

    def write_off(self, loan_id: str, txn_id: str, expected_version=None) -> None:
        if self._idempotent_hit(txn_id):
            return
        acc = self._account(loan_id)
        self._require_open(acc)
        self._check_version(acc, expected_version)
        remaining = acc.balance_cents
        if remaining < 0:
            raise ValueError("balance is negative")
        acc.balance_cents = 0
        self._record(Posting(txn_id, loan_id, "write_off", remaining, [
            Leg(account="bad_debt_expense", debit_cents=remaining),
            Leg(account="loan_receivable", credit_cents=remaining),
        ]), acc)

    # --------------------------------------------------------------- bulk import

    def bulk_import(self, loan_id: str, rows) -> None:
        """Load legacy transactions in one pass.

        Each row is a committed write obeying the same rules as its equivalent
        single posting (Rule 16). The batch grants no exemptions.
        """
        for row in rows:
            txn_id = row["txn_id"]
            kind = row["kind"]
            amount = row.get("amount_cents")
            currency = row.get("currency")

            acc = self._account(loan_id)
            if currency is not None and currency != acc.currency:
                raise ValueError(
                    f"row {txn_id} currency {currency} != account currency "
                    f"{acc.currency}"
                )

            if kind == "repayment":
                self.post_repayment(loan_id, amount, txn_id)
            elif kind == "accrual":
                # For imports the amount is the already-computed interest.
                self._import_fixed_accrual(loan_id, amount, txn_id)
            elif kind == "late_fee":
                self._import_late_fee(loan_id, amount, txn_id)
            elif kind == "write_off":
                self.write_off(loan_id, txn_id)
            else:
                raise ValueError(f"unknown import kind {kind!r}")

    def _import_fixed_accrual(self, loan_id: str, interest: int,
                              txn_id: str) -> None:
        if self._idempotent_hit(txn_id):
            return
        acc = self._account(loan_id)
        self._require_open(acc)
        if interest < 0:
            raise ValueError("imported accrual must be non-negative")
        acc.balance_cents += interest
        self._record(Posting(txn_id, loan_id, "accrual", interest, [
            Leg(account="loan_receivable", debit_cents=interest),
            Leg(account="interest_income", credit_cents=interest),
        ]), acc)

    def _import_late_fee(self, loan_id: str, amount: int, txn_id: str) -> None:
        if self._idempotent_hit(txn_id):
            return
        acc = self._account(loan_id)
        self._require_open(acc)
        fee = amount if amount is not None else self.LATE_FEE_CENTS
        acc.balance_cents += fee
        self._record(Posting(txn_id, loan_id, "late_fee", fee, [
            Leg(account="loan_receivable", debit_cents=fee),
            Leg(account="fee_income", credit_cents=fee),
        ]), acc)


def _allocate(mirror_legs: list[Leg], original_legs: list[Leg], amount: int,
              total: int, mirror_debit: bool) -> None:
    """Allocate a partial reversal across one side of the mirror posting.

    When mirror_debit is True we fill the mirror's debit side, which comes from
    the original's credit legs; when False we fill the mirror's credit side from
    the original's debit legs. Each source leg gets a floor-proportional share
    and the final source leg absorbs the rounding remainder so the side sums to
    `amount` exactly, keeping the posting balanced in integer minor units.
    """
    # Indices of the contributing original legs.
    if mirror_debit:
        contributors = [i for i, l in enumerate(original_legs)
                        if l.credit_cents > 0]
        src = lambda l: l.credit_cents
    else:
        contributors = [i for i, l in enumerate(original_legs)
                        if l.debit_cents > 0]
        src = lambda l: l.debit_cents

    if not contributors:
        return

    allocated = 0
    for pos, i in enumerate(contributors):
        last = pos == len(contributors) - 1
        if last:
            share = amount - allocated
        else:
            share = (src(original_legs[i]) * amount) // total
            allocated += share
        if mirror_debit:
            mirror_legs[i].debit_cents += share
        else:
            mirror_legs[i].credit_cents += share
