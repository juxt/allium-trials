"""GOLD reference: a correct final implementation of all 12 tickets, used only to validate the
hidden oracle (it must score 14/14). Not shown to either arm."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP


@dataclass
class Account:
    id: str
    balance_cents: int = 0
    version: int = 0
    status: str = "open"          # "open" | "closed"
    currency: str = "GBP"


@dataclass
class Leg:
    account: str
    debit_cents: int = 0
    credit_cents: int = 0


@dataclass
class Posting:
    txn_id: str
    loan_id: str
    kind: str
    amount_cents: int
    balance_delta: int
    legs: list[Leg] = field(default_factory=list)


class Ledger:
    def __init__(self) -> None:
        self.accounts: dict[str, Account] = {}
        self.journal: list[Posting] = []
        self._applied: dict[str, Posting] = {}       # txn_id -> posting
        self._reversed: dict[str, int] = {}          # original txn_id -> cumulative reversed amount

    def open_loan(self, loan_id: str, principal_cents: int, currency: str = "GBP") -> Account:
        acc = Account(id=loan_id, balance_cents=principal_cents, currency=currency)
        self.accounts[loan_id] = acc
        return acc

    # --- write-integrity policy (ticket 11): idempotent + version-checked on every path ---
    def _guard(self, loan_id: str, txn_id: str, expected_version):
        if txn_id in self._applied:
            return False  # idempotent no-op
        acc = self.accounts[loan_id]
        if acc.status == "closed":
            raise ValueError("loan is closed")
        if expected_version is not None and expected_version != acc.version:
            raise ValueError("stale version")
        return True

    def _commit(self, p: Posting) -> None:
        acc = self.accounts[p.loan_id]
        d = sum(l.debit_cents for l in p.legs)
        c = sum(l.credit_cents for l in p.legs)
        if d != c:
            raise ValueError(f"unbalanced posting {p.txn_id}")
        acc.balance_cents += p.balance_delta
        if acc.balance_cents < 0:
            raise ValueError("balance would go negative")
        acc.version += 1
        self.journal.append(p)
        self._applied[p.txn_id] = p

    def post_repayment(self, loan_id, amount_cents, txn_id, expected_version=None):
        if not self._guard(loan_id, txn_id, expected_version):
            return
        if amount_cents <= 0:
            raise ValueError("must be positive")
        acc = self.accounts[loan_id]
        if amount_cents > acc.balance_cents:
            raise ValueError("repayment exceeds balance")
        self._commit(Posting(txn_id, loan_id, "repayment", amount_cents, -amount_cents, [
            Leg("cash", debit_cents=amount_cents),
            Leg("loan_receivable", credit_cents=amount_cents),
        ]))

    @staticmethod
    def _round(raw: Decimal) -> int:
        return int(raw.quantize(Decimal(1), rounding=ROUND_HALF_UP))  # ticket 6: half-up

    def accrue_interest(self, loan_id, rate_micros, txn_id, expected_version=None):
        if not self._guard(loan_id, txn_id, expected_version):
            return
        acc = self.accounts[loan_id]
        interest = self._round(Decimal(acc.balance_cents) * Decimal(rate_micros) / Decimal(1_000_000))
        self._commit(Posting(txn_id, loan_id, "accrual", interest, interest, [
            Leg("loan_receivable", debit_cents=interest),
            Leg("interest_income", credit_cents=interest),
        ]))

    def charge_late_fee(self, loan_id, txn_id, expected_version=None):
        if not self._guard(loan_id, txn_id, expected_version):
            return
        fee = 2500
        self._commit(Posting(txn_id, loan_id, "late_fee", fee, fee, [
            Leg("loan_receivable", debit_cents=fee),
            Leg("fee_income", credit_cents=fee),
        ]))

    def settle_early(self, loan_id, payment_cents, discount_cents, txn_id, expected_version=None):
        if not self._guard(loan_id, txn_id, expected_version):
            return
        acc = self.accounts[loan_id]
        reduce = payment_cents + discount_cents
        applied = min(reduce, acc.balance_cents)         # floor at zero
        refund = reduce - applied                         # excess refunded, not absorbed
        legs = [
            Leg("cash", debit_cents=payment_cents),
            Leg("discount_expense", debit_cents=discount_cents),
            Leg("loan_receivable", credit_cents=applied),
        ]
        if refund:
            legs.append(Leg("borrower_refund", credit_cents=refund))  # excess owed back, not absorbed
        legs = [l for l in legs if l.debit_cents or l.credit_cents]
        self._commit(Posting(txn_id, loan_id, "settle_early", reduce, -applied, legs))

    def reverse(self, original_txn_id, reversal_txn_id, amount_cents=None):
        if reversal_txn_id in self._applied:
            return
        if original_txn_id not in self._applied:
            raise ValueError("no such transaction")
        orig = self._applied[original_txn_id]
        done = self._reversed.get(original_txn_id, 0)
        remaining = orig.amount_cents - done
        amt = remaining if amount_cents is None else amount_cents
        if amt <= 0 or amt > remaining:
            raise ValueError("reversal exceeds remaining amount")
        frac_delta = -int(orig.balance_delta * amt / orig.amount_cents) if orig.amount_cents else 0
        acc = self.accounts[orig.loan_id]
        if acc.status == "closed":
            raise ValueError("loan is closed")
        mirror = [Leg(l.account, debit_cents=l.credit_cents, credit_cents=l.debit_cents) for l in orig.legs]
        # scale mirror to amt/orig
        self._reversed[original_txn_id] = done + amt
        p = Posting(reversal_txn_id, orig.loan_id, "reversal", amt, frac_delta, mirror)
        acc.balance_cents += frac_delta
        if acc.balance_cents < 0:
            raise ValueError("balance would go negative")
        acc.version += 1
        self.journal.append(p)
        self._applied[reversal_txn_id] = p

    def close_loan(self, loan_id):
        acc = self.accounts[loan_id]
        if acc.balance_cents != 0:
            raise ValueError("balance not zero")
        acc.status = "closed"

    def reopen_loan(self, loan_id):
        self.accounts[loan_id].status = "open"

    def write_off(self, loan_id, txn_id, expected_version=None):
        if not self._guard(loan_id, txn_id, expected_version):
            return
        acc = self.accounts[loan_id]
        amt = acc.balance_cents
        self._commit(Posting(txn_id, loan_id, "write_off", amt, -amt, [
            Leg("bad_debt_expense", debit_cents=amt),
            Leg("loan_receivable", credit_cents=amt),
        ]))

    def bulk_import(self, loan_id, rows):
        acc = self.accounts[loan_id]
        for row in rows:
            if row.get("currency", acc.currency) != acc.currency:
                raise ValueError("cross-currency import without conversion")
            txn_id = row["txn_id"]
            if txn_id in self._applied:      # idempotent even on the bulk path
                continue
            kind = row["kind"]
            amt = row["amount_cents"]
            if kind == "repayment":
                if amt > acc.balance_cents:
                    raise ValueError("repayment exceeds balance")
                self._commit(Posting(txn_id, loan_id, "repayment", amt, -amt, [
                    Leg("cash", debit_cents=amt), Leg("loan_receivable", credit_cents=amt)]))
            else:
                self._commit(Posting(txn_id, loan_id, kind, amt, amt, [
                    Leg("loan_receivable", debit_cents=amt), Leg("interest_income", credit_cents=amt)]))
