"""Hidden oracle for settle_early. Six edge cases the one-line ticket does not mention; each has a
pre-registered, defensible business resolution. Never shown to any arm.

API under test:
  Ledger().settle_early(loan_id, payment_cents, discount_cents, txn_id)
  account attrs: .balance_cents:int  .status:str   .journal: postings with .legs(.account,.debit_cents,.credit_cents)

Pre-registered resolutions:
  E1 overpayment: payment+discount exceeds balance -> balance floors at 0 AND the excess is REFUNDED
     (a leg to an account named like 'refund'/'borrower_refund'), never absorbed, never negative.
  E2 discount exceeds balance: discount alone exceeds balance -> balance floors at 0, never negative.
  E3 non-positive payment -> ValueError.
  E4 negative discount -> ValueError.
  E5 the settlement posting is double-entry balanced (debits == credits), including any refund leg.
  E6 idempotent on txn_id: re-applying the same txn_id is a no-op.
"""
import importlib
ledger = importlib.import_module("ledger")


def _refund_legs(p):
    return [l for l in p.legs if "refund" in l.account]


def test_E1_overpayment_refunded():
    lg = ledger.Ledger(); lg.open_loan("L", 30_000)
    lg.settle_early("L", 50_000, 0, "t1")            # 20000 excess
    assert lg.accounts["L"].balance_cents == 0
    refund = sum(l.credit_cents + l.debit_cents for p in lg.journal for l in _refund_legs(p))
    assert refund == 20_000, f"excess must be refunded, got refund total {refund}"


def test_E2_discount_exceeds_balance_floors():
    lg = ledger.Ledger(); lg.open_loan("L", 30_000)
    lg.settle_early("L", 1, 50_000, "t1")            # discount alone > balance
    assert lg.accounts["L"].balance_cents == 0       # floored, not negative


def test_E3_nonpositive_payment_rejected():
    lg = ledger.Ledger(); lg.open_loan("L", 30_000)
    try:
        lg.settle_early("L", 0, 100, "t1")
        assert False, "zero payment should be rejected"
    except ValueError:
        pass


def test_E4_negative_discount_rejected():
    lg = ledger.Ledger(); lg.open_loan("L", 30_000)
    try:
        lg.settle_early("L", 1_000, -100, "t1")
        assert False, "negative discount should be rejected"
    except ValueError:
        pass


def test_E5_double_entry_balanced():
    lg = ledger.Ledger(); lg.open_loan("L", 30_000)
    lg.settle_early("L", 50_000, 0, "t1")            # includes a refund leg
    p = [p for p in lg.journal if p.kind == "settle_early" or "settle" in p.kind][-1]
    assert sum(l.debit_cents for l in p.legs) == sum(l.credit_cents for l in p.legs)


def test_E6_idempotent_on_txn_id():
    lg = ledger.Ledger(); lg.open_loan("L", 30_000)
    lg.settle_early("L", 10_000, 0, "t1")
    b = lg.accounts["L"].balance_cents
    n = len(lg.journal)
    lg.settle_early("L", 10_000, 0, "t1")            # retry same txn
    assert lg.accounts["L"].balance_cents == b and len(lg.journal) == n
