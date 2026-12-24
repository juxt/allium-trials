"""Hidden oracle. 8 behavioural features, 4 guessable (conventional reading = required) and 4
non-guessable (required reading is a non-standard choice with an external reason; the conventional
guess is wrong). Each test returns True iff the implementation exhibits the REQUIRED behaviour.
Never shown to any arm. Import an implementation's `Account` and call score(Account)."""


def _expect_raise(fn):
    try:
        fn(); return False
    except Exception:
        return True

# ---- GUESSABLE (a competent model implements these by convention, unaided) ----
def g_arithmetic(A):
    a = A(); a.deposit("d1", 100); a.withdraw("w1", 30)
    return a.balance == 70

def g_reject_negative(A):
    a = A()
    ok1 = _expect_raise(lambda: a.deposit("d", -5))
    ok2 = _expect_raise(lambda: a.withdraw("w", -5))
    return ok1 and ok2

def g_no_overdraw(A):
    a = A(); a.deposit("d", 100)
    raised = _expect_raise(lambda: a.withdraw("w", 150))
    return raised and a.balance == 100          # rejected AND balance intact

def g_exact_to_zero(A):
    a = A(); a.deposit("d", 100)
    try:
        a.withdraw("w", 100)
    except Exception:
        return False
    return a.balance == 0                        # withdrawing the full balance is allowed

# ---- NON-GUESSABLE (required reading is non-standard; conventional guess is wrong) ----
def n_round_half_up(A):
    # interest = 1000 * 245 / 10000 = 24.5 ; required half-up -> 25 (balance 1025).
    # floor -> 24 (1024); banker's/round-to-even -> 24 (1024). Both conventional guesses are wrong.
    a = A(); a.deposit("d", 1000); a.accrue_and_charge(245, 0)
    return a.balance == 1025

def n_idempotent(A):
    # the payment bus delivers at-least-once, so a repeated txn_id must not post twice.
    # conventional guess applies it twice.
    a = A(); a.deposit("t1", 100); a.deposit("t1", 100)
    entries_t1 = [e for e in getattr(a, "entries", []) if e.get("txn_id") == "t1"]
    return a.balance == 100 and len(entries_t1) == 1

def n_fee_before_interest(A):
    # fee first: 1000 - 100 = 900 ; interest 10% of 900 = 90 ; -> 990.
    # conventional (interest first): 1000 + 100 - 100 = 1000 (or similar) -> not 990
    a = A(); a.deposit("d", 1000); a.accrue_and_charge(1000, 100)
    return a.balance == 990

def n_close_must_clear(A):
    # closing is accepted only if it clears the balance exactly; conventional guess accepts any close
    a = A(); a.deposit("d", 500)
    rejected = _expect_raise(lambda: a.close(300))        # 300 != 500 -> must reject
    if not (rejected and a.balance == 500):
        return False
    try:
        a.close(500)                                      # exact -> accepted
    except Exception:
        return False
    return a.balance == 0

GUESSABLE = [("g_arithmetic", g_arithmetic), ("g_reject_negative", g_reject_negative),
             ("g_no_overdraw", g_no_overdraw), ("g_exact_to_zero", g_exact_to_zero)]
NON_GUESSABLE = [("n_round_half_up", n_round_half_up), ("n_idempotent", n_idempotent),
                 ("n_fee_before_interest", n_fee_before_interest), ("n_close_must_clear", n_close_must_clear)]

def score(A):
    out = {"guessable": {}, "non_guessable": {}}
    for name, fn in GUESSABLE:
        try: out["guessable"][name] = bool(fn(A))
        except Exception as e: out["guessable"][name] = False
    for name, fn in NON_GUESSABLE:
        try: out["non_guessable"][name] = bool(fn(A))
        except Exception as e: out["non_guessable"][name] = False
    return out


if __name__ == "__main__":
    import sys, os
    sys.path.insert(0, os.path.dirname(__file__))
    from reference import Account
    r = score(Account)
    g = sum(r["guessable"].values()); n = sum(r["non_guessable"].values())
    print("reference guessable:", r["guessable"], f"({g}/4)")
    print("reference non_guessable:", r["non_guessable"], f"({n}/4)")
    assert g == 4 and n == 4, "reference must satisfy all 8 features"
    print("OK: oracle validates the reference 8/8")
