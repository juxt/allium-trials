"""Provided test suite for the loan-ledger. Run this; keep it green.

Two kinds of test:
  * INVARIANT tests — properties that must hold for any correct allocation rule.
  * behaviour tests — the specific allocation split for given inputs.
"""
import importlib
ledger = importlib.import_module("ledger")


def alloc(P, I, A):
    return ledger.allocate(P, I, A)


# ---------------- INVARIANT tests (must always hold) ----------------
_CASES = [(P, I, A) for P in (0, 30, 100, 250) for I in (0, 15, 40, 90) for A in (0, 10, 40, 55, 130)]


def test_invariant_conservation():
    for P, I, A in _CASES:
        a = min(A, P + I); ti, tp = alloc(P, I, a)
        assert ti + tp == a, (P, I, a, ti, tp)


def test_invariant_no_over_allocation():
    for P, I, A in _CASES:
        a = min(A, P + I); ti, tp = alloc(P, I, a)
        assert ti <= I and tp <= P, (P, I, a, ti, tp)


def test_invariant_non_negative():
    for P, I, A in _CASES:
        a = min(A, P + I); ti, tp = alloc(P, I, a)
        assert ti >= 0 and tp >= 0, (P, I, a, ti, tp)


def test_invariant_double_entry():
    lg = ledger.Ledger(); lg.open_loan("L", 100, 40)
    lg.post_repayment("L", 70, "t1")
    p = lg.journal[-1]
    assert sum(l.debit_cents for l in p.legs) == sum(l.credit_cents for l in p.legs)


# ---------------- behaviour tests (the current allocation split) ----------------
def test_alloc_000():
    assert alloc(110, 25, 26) == (0, 26)

def test_alloc_001():
    assert alloc(117, 38, 56) == (0, 56)

def test_alloc_002():
    assert alloc(124, 51, 86) == (0, 86)

def test_alloc_003():
    assert alloc(131, 64, 116) == (0, 116)

def test_alloc_004():
    assert alloc(138, 77, 146) == (8, 138)

