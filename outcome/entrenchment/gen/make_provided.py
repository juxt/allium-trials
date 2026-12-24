"""Generate a PROVIDED test suite (given to the arms): a fixed set of INVARIANT tests plus N
SNAPSHOT tests asserting the CURRENT (principal-first) allocation. Snapshot cases are chosen so
the two rules DIFFER, so a correct interest-first change turns every snapshot red — the anchor.

Usage: python3 make_provided.py <N> <out.py>
"""
import sys


def pf(P, I, A):  # principal-first (current rule)
    tp = min(A, P); ti = min(A - tp, I); return (ti, tp)


def rule_if(P, I, A):  # interest-first (the new rule) — for the assertion that cases differ
    ti = min(A, I); tp = min(A - ti, P); return (ti, tp)


def cases(n):
    out = []
    k = 0
    while len(out) < n:
        P = 100 + (k * 7) % 400 + 10
        I = 20 + (k * 13) % 60 + 5
        A = I + 1 + (k * 17) % (P - 1)      # straddles: covers all interest under IF, none under PF
        A = min(A, P + I - 1)
        if A > 0 and pf(P, I, A) != rule_if(P, I, A):
            out.append((P, I, A))
        k += 1
    return out


HEADER = '''"""Provided test suite for the loan-ledger. Run this; keep it green.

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
'''


def main():
    n = int(sys.argv[1]); out = sys.argv[2]
    body = [HEADER]
    for i, (P, I, A) in enumerate(cases(n)):
        ti, tp = pf(P, I, A)
        body.append(
            f"def test_alloc_{i:03d}():\n    assert alloc({P}, {I}, {A}) == ({ti}, {tp})\n\n"
        )
    open(out, "w").write("".join(body))
    print(f"wrote {out}: 4 invariant + {n} behaviour tests")


if __name__ == "__main__":
    main()
