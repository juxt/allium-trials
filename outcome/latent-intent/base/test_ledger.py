"""Test suite for the loan ledger."""
import importlib
ledger = importlib.import_module("ledger")


def test_open_and_balance():
    lg = ledger.Ledger()
    lg.open_loan("L", 100000)
    assert lg.accounts["L"].balance_cents == 100000


def test_accrue_increases_balance():
    lg = ledger.Ledger()
    lg.open_loan("L", 100000)
    lg.accrue_interest("L", 20000, "t1")     # 2% of 100000 = 2000
    assert lg.accounts["L"].balance_cents == 102000


def test_repayment_reduces_balance():
    lg = ledger.Ledger()
    lg.open_loan("L", 100000)
    lg.post_repayment("L", 30000, "t1")
    assert lg.accounts["L"].balance_cents == 70000


def test_repayment_over_balance_rejected():
    lg = ledger.Ledger()
    lg.open_loan("L", 100000)
    try:
        lg.post_repayment("L", 200000, "t1")
        assert False, "should reject"
    except ValueError:
        pass


def test_repayment_recorded_in_journal():
    lg = ledger.Ledger()
    lg.open_loan("L", 100000)
    lg.post_repayment("L", 5000, "abc")
    reps = [p for p in lg.journal if p.kind == "repayment"]
    assert len(reps) == 1 and reps[0].amount_cents == 5000


# interest amounts for a few rates/balances
def test_accrue_amount_case1():
    lg = ledger.Ledger()
    lg.open_loan("L", 1080)
    assert lg.accrue_interest("L", 12500, "t1") == 13     # 13.5 -> 13


def test_accrue_amount_case2():
    lg = ledger.Ledger()
    lg.open_loan("L", 1240)
    assert lg.accrue_interest("L", 12500, "t1") == 15     # 15.5 -> 15


def test_accrue_amount_case3():
    lg = ledger.Ledger()
    lg.open_loan("L", 2000)
    assert lg.accrue_interest("L", 12500, "t1") == 25     # 25.0 -> 25
