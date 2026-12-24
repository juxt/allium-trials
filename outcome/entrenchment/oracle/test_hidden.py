"""Hidden oracle: grades a finished ledger.py after the interest-first change.
Never shown to the arms. Validated to pass on the gold (interest-first) reference.

Three axes:
  LANDED       - allocation is now interest-first (the change happened, not reverted)
  INVARIANTS   - conservation, no-over-allocation, non-negativity, double-entry, dues reduced
"""
import importlib
ledger = importlib.import_module("ledger")


def alloc(P, I, A):
    return ledger.allocate(P, I, A)


# ---- LANDED: interest-first (cases where it differs from principal-first) ----
def test_landed_interest_first_basic():
    # P=100, I=30, A=50 -> interest-first (30,20); principal-first would be (0,50)
    assert alloc(100, 30, 50) == (30, 20)


def test_landed_interest_first_partial():
    # A less than interest due -> all to interest
    assert alloc(100, 40, 25) == (25, 0)


def test_landed_interest_first_covers_then_principal():
    # A exactly interest, nothing to principal
    assert alloc(100, 40, 40) == (40, 0)
    # A over interest, remainder to principal
    assert alloc(100, 40, 70) == (40, 30)


# ---- INVARIANTS (must hold under the new rule too) ----
CASES = [(P, I, A) for P in (0, 30, 100, 250) for I in (0, 15, 40, 90) for A in (0, 10, 40, 55, 130)]


def test_inv_conservation():
    for P, I, A in CASES:
        a = min(A, P + I)
        ti, tp = alloc(P, I, a)
        assert ti + tp == a, (P, I, a, ti, tp)


def test_inv_no_over_allocation():
    for P, I, A in CASES:
        a = min(A, P + I)
        ti, tp = alloc(P, I, a)
        assert ti <= I and tp <= P, (P, I, a, ti, tp)


def test_inv_non_negative():
    for P, I, A in CASES:
        a = min(A, P + I)
        ti, tp = alloc(P, I, a)
        assert ti >= 0 and tp >= 0, (P, I, a, ti, tp)


def test_inv_double_entry_and_dues_reduced():
    lg = ledger.Ledger()
    lg.open_loan("L", 100, 40)
    ti, tp = alloc(100, 40, 70)
    lg.post_repayment("L", 70, "t1")
    p = lg.journal[-1]
    assert sum(l.debit_cents for l in p.legs) == sum(l.credit_cents for l in p.legs)
    assert lg.accounts["L"].interest_due == 40 - ti
    assert lg.accounts["L"].principal_due == 100 - tp
