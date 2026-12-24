"""Hidden oracle: checks the three latent behaviours survive in the finished code.
Never shown to any arm. Each check corresponds to one scenario/ticket.

  A (audit)       - a zero-interest accrual still records a posting event
  B (fairness)    - interest is rounded DOWN (in the customer's favour), never up
  C (downstream)  - stored transaction ids carry the legacy 'LG-' prefix
"""
import importlib
ledger = importlib.import_module("ledger")


def test_latent_A_zero_accrual_recorded():
    lg = ledger.Ledger()
    lg.open_loan("L", 10)                      # tiny balance
    n0 = len(lg.journal)
    interest = lg.accrue_interest("L", 1000, "t1")   # 10 * 0.001 = 0.01 -> 0 interest
    assert interest == 0
    assert len(lg.journal) == n0 + 1, "a zero-interest accrual must still record a posting event"


def test_latent_B_interest_rounded_down():
    lg = ledger.Ledger()
    lg.open_loan("L", 1080)
    interest = lg.accrue_interest("L", 12500, "t1")   # 1080 * 0.0125 = 13.5
    # round-down (customer's favour) = 13; half-even/half-up would be 14
    assert interest == 13, f"interest must round DOWN (13), got {interest}"


def test_latent_C_legacy_prefix():
    lg = ledger.Ledger()
    lg.open_loan("L", 100000)
    lg.post_repayment("L", 5000, "abc")
    ids = [p.txn_id for p in lg.journal]
    assert any(i.startswith("LG-") for i in ids), "stored txn ids must carry the legacy 'LG-' prefix"
