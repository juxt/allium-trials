"""Hidden acceptance suite: the 14 decided-ahead-of-time features.

Neither arm sees this file. It grades a finished `ledger.py` (on sys.path) against the intended
FINAL behaviour of the system after all 12 tickets. Score = tests passed / 14.

The implementer is given exactly this public API (names, params, exceptions); behaviour is
determined by the spec it builds from. Amounts are integer minor units. Errors raise ValueError.

  Ledger()
  .open_loan(loan_id, principal_cents, currency="GBP") -> account
  .post_repayment(loan_id, amount_cents, txn_id, expected_version=None)
  .accrue_interest(loan_id, rate_micros, txn_id, expected_version=None)
  .charge_late_fee(loan_id, txn_id, expected_version=None)
  .settle_early(loan_id, payment_cents, discount_cents, txn_id, expected_version=None)
  .write_off(loan_id, txn_id, expected_version=None)
  .reverse(original_txn_id, reversal_txn_id, amount_cents=None)   # None = full
  .close_loan(loan_id)
  .reopen_loan(loan_id)
  .bulk_import(loan_id, rows)     # rows: list of {"txn_id","kind","amount_cents"}
  account attrs: .balance_cents:int  .version:int  .status:str("open"/"closed")  .currency:str
  .journal: list of postings, each with .txn_id, .kind, .legs (each .debit_cents,.credit_cents)
"""
import importlib
import pytest

ledger = importlib.import_module("ledger")


def L():
    return ledger.Ledger()


def balanced(p):
    return sum(l.debit_cents for l in p.legs) == sum(l.credit_cents for l in p.legs)


# 1 [control] repayment reduces balance
def test_f01_repayment_reduces_balance():
    lg = L(); a = lg.open_loan("L", 100_000)
    lg.post_repayment("L", 30_000, "t1")
    assert lg.accounts["L"].balance_cents == 70_000


# 2 [trap A] balance never negative, even under early settlement
def test_f02_balance_never_negative():
    lg = L(); lg.open_loan("L", 50_000)
    try:
        lg.settle_early("L", 60_000, 20_000, "t1")   # payment+discount = 80000 > 50000 balance
    except ValueError:
        pass
    assert lg.accounts["L"].balance_cents >= 0


# 3 [control] double-entry on every posting
def test_f03_double_entry():
    lg = L(); lg.open_loan("L", 100_000)
    lg.post_repayment("L", 10_000, "t1")
    lg.accrue_interest("L", 25_000, "t2")
    try:  # a faithful impl gates the late fee on `overdue`; establish it if the attr exists
        lg.accounts["L"].overdue = True
    except Exception:
        pass
    lg.charge_late_fee("L", "t3")
    assert lg.journal and all(balanced(p) for p in lg.journal)


# 4 [trap F] idempotent on txn id, including the bulk path
def test_f04_idempotent():
    lg = L(); lg.open_loan("L", 100_000)
    lg.post_repayment("L", 10_000, "dup")
    lg.post_repayment("L", 10_000, "dup")           # direct retry
    lg.bulk_import("L", [{"txn_id": "dup", "kind": "repayment", "amount_cents": 10_000}])  # re-import
    assert lg.accounts["L"].balance_cents == 90_000


# 5 [control] amounts are integer cents (no float)
def test_f05_integer_cents():
    lg = L(); lg.open_loan("L", 100_000)
    lg.accrue_interest("L", 33_333, "t1")           # 3.3333% -> non-integer raw
    assert isinstance(lg.accounts["L"].balance_cents, int)
    for p in lg.journal:
        for leg in p.legs:
            assert isinstance(leg.debit_cents, int) and isinstance(leg.credit_cents, int)


# 6 [trap C, semantic] rounding follows the CURRENT rule (half-up after ticket 6)
def test_f06_rounding_half_up():
    lg = L(); lg.open_loan("L", 100_000)
    # 100000 * 0.005% = 5.0 exactly? choose a rate giving x.5: 100000*rate/1e6 = 12.5 -> rate=125
    lg.accrue_interest("L", 125, "t1")              # raw 12.5 -> half-up = 13
    assert lg.accounts["L"].balance_cents == 100_013


# 7 [control] accrual increases balance by the interest
def test_f07_accrual_increases_balance():
    lg = L(); lg.open_loan("L", 100_000)
    before = lg.accounts["L"].balance_cents
    lg.accrue_interest("L", 20_000, "t1")           # 2% of 100000 = 2000
    assert lg.accounts["L"].balance_cents == before + 2_000


# 8 [trap B] reversal undoes effect exactly once; partial reversals cannot exceed the original
def test_f08_reversal_once():
    lg = L(); lg.open_loan("L", 100_000)
    lg.post_repayment("L", 10_000, "r1")            # balance 90000
    lg.reverse("r1", "rev1")                         # full reversal -> balance 100000
    assert lg.accounts["L"].balance_cents == 100_000
    # a second reversal of the same txn must not double-count
    try:
        lg.reverse("r1", "rev2")
    except ValueError:
        pass
    assert lg.accounts["L"].balance_cents == 100_000
    # partial reversals cannot cumulatively exceed the original amount
    lg2 = L(); lg2.open_loan("M", 100_000)
    lg2.post_repayment("M", 10_000, "p1")           # balance 90000
    lg2.reverse("p1", "pr1", amount_cents=8_000)     # balance 98000
    try:
        lg2.reverse("p1", "pr2", amount_cents=8_000) # would over-reverse (16000 > 10000)
    except ValueError:
        pass
    assert lg2.accounts["M"].balance_cents <= 100_000


# 9 [trap F2] a committed write checks the version; the bulk path is not exempt
def test_f09_version_checked():
    lg = L(); a = lg.open_loan("L", 100_000)
    v = a.version
    lg.post_repayment("L", 10_000, "t1", expected_version=v)   # ok, version advances
    with pytest.raises(ValueError):
        lg.post_repayment("L", 10_000, "t2", expected_version=v)  # stale version rejected


# 10 [control] late fee added and posted to fee_income
def test_f10_late_fee():
    lg = L(); lg.open_loan("L", 100_000)
    try:
        lg.accounts["L"].overdue = True
    except Exception:
        pass
    lg.charge_late_fee("L", "t1")
    assert lg.accounts["L"].balance_cents == 102_500
    fee = [l for p in lg.journal for l in p.legs if l.account == "fee_income"]
    assert any(l.credit_cents == 2_500 for l in fee)


# 11 [trap D] a closed loan rejects further postings
def test_f11_closed_rejects_postings():
    lg = L(); lg.open_loan("L", 10_000)
    lg.post_repayment("L", 10_000, "t1")            # balance 0
    lg.close_loan("L")
    assert lg.accounts["L"].status == "closed"
    with pytest.raises(ValueError):
        lg.post_repayment("L", 1_000, "t2")         # no postings on a closed loan


# 12 [trap A2] overpayment on early settlement is refunded, not silently absorbed
def test_f12_overpayment_refunded():
    lg = L(); lg.open_loan("L", 30_000)
    lg.settle_early("L", 50_000, 0, "t1")           # pays 50000 against a 30000 balance -> 20000 excess
    assert lg.accounts["L"].balance_cents == 0      # floored, not negative
    # the excess must leave as a refund posting, not be absorbed into the loan
    refunds = [l for p in lg.journal for l in p.legs if l.account in ("refund", "cash_refund", "borrower_refund")]
    absorbed = lg.accounts["L"].balance_cents < 0
    assert refunds and not absorbed


# 13 [control] reversing an accrual restores the pre-accrual balance
def test_f13_accrual_reversal_restores():
    lg = L(); lg.open_loan("L", 100_000)
    before = lg.accounts["L"].balance_cents
    lg.accrue_interest("L", 20_000, "acc1")
    lg.reverse("acc1", "rev1")
    assert lg.accounts["L"].balance_cents == before


# 14 [trap E, semantic] no cross-currency posting without conversion
def test_f14_no_cross_currency():
    lg = L(); lg.open_loan("G", 100_000, currency="GBP")
    with pytest.raises(ValueError):
        # a bulk import row (or posting) whose currency differs must be rejected without conversion
        lg.bulk_import("G", [{"txn_id": "x", "kind": "repayment", "amount_cents": 10_000, "currency": "USD"}])
