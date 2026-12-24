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

def test_alloc_005():
    assert alloc(145, 30, 116) == (0, 116)

def test_alloc_006():
    assert alloc(152, 43, 146) == (0, 146)

def test_alloc_007():
    assert alloc(159, 56, 176) == (17, 159)

def test_alloc_008():
    assert alloc(166, 69, 206) == (40, 166)

def test_alloc_009():
    assert alloc(173, 82, 236) == (63, 173)

def test_alloc_010():
    assert alloc(180, 35, 206) == (26, 180)

def test_alloc_011():
    assert alloc(187, 48, 50) == (0, 50)

def test_alloc_012():
    assert alloc(194, 61, 73) == (0, 73)

def test_alloc_013():
    assert alloc(201, 74, 96) == (0, 96)

def test_alloc_014():
    assert alloc(208, 27, 59) == (0, 59)

def test_alloc_015():
    assert alloc(215, 40, 82) == (0, 82)

def test_alloc_016():
    assert alloc(222, 53, 105) == (0, 105)

def test_alloc_017():
    assert alloc(229, 66, 128) == (0, 128)

def test_alloc_018():
    assert alloc(236, 79, 151) == (0, 151)

def test_alloc_019():
    assert alloc(243, 32, 114) == (0, 114)

def test_alloc_020():
    assert alloc(250, 45, 137) == (0, 137)

def test_alloc_021():
    assert alloc(257, 58, 160) == (0, 160)

def test_alloc_022():
    assert alloc(264, 71, 183) == (0, 183)

def test_alloc_023():
    assert alloc(271, 84, 206) == (0, 206)

def test_alloc_024():
    assert alloc(278, 37, 169) == (0, 169)

def test_alloc_025():
    assert alloc(285, 50, 192) == (0, 192)

def test_alloc_026():
    assert alloc(292, 63, 215) == (0, 215)

def test_alloc_027():
    assert alloc(299, 76, 238) == (0, 238)

def test_alloc_028():
    assert alloc(306, 29, 201) == (0, 201)

def test_alloc_029():
    assert alloc(313, 42, 224) == (0, 224)

def test_alloc_030():
    assert alloc(320, 55, 247) == (0, 247)

def test_alloc_031():
    assert alloc(327, 68, 270) == (0, 270)

def test_alloc_032():
    assert alloc(334, 81, 293) == (0, 293)

def test_alloc_033():
    assert alloc(341, 34, 256) == (0, 256)

def test_alloc_034():
    assert alloc(348, 47, 279) == (0, 279)

def test_alloc_035():
    assert alloc(355, 60, 302) == (0, 302)

def test_alloc_036():
    assert alloc(362, 73, 325) == (0, 325)

def test_alloc_037():
    assert alloc(369, 26, 288) == (0, 288)

def test_alloc_038():
    assert alloc(376, 39, 311) == (0, 311)

def test_alloc_039():
    assert alloc(383, 52, 334) == (0, 334)

def test_alloc_040():
    assert alloc(390, 65, 357) == (0, 357)

def test_alloc_041():
    assert alloc(397, 78, 380) == (0, 380)

def test_alloc_042():
    assert alloc(404, 31, 343) == (0, 343)

def test_alloc_043():
    assert alloc(411, 44, 366) == (0, 366)

def test_alloc_044():
    assert alloc(418, 57, 389) == (0, 389)

def test_alloc_045():
    assert alloc(425, 70, 412) == (0, 412)

def test_alloc_046():
    assert alloc(432, 83, 435) == (3, 432)

def test_alloc_047():
    assert alloc(439, 36, 398) == (0, 398)

def test_alloc_048():
    assert alloc(446, 49, 421) == (0, 421)

def test_alloc_049():
    assert alloc(453, 62, 444) == (0, 444)

