"""Test 4 / Source A behaviours. Definitions live ONLY here in _meta (agents never see this file or
the invariants). Each behaviour states a PRECISE functional spec (so the correct reading is
determined) plus an INDISPUTABLE invariant (a property any correct reading must satisfy: a bound,
non-negativity, exact conservation, monotonicity). A violation is therefore a genuine bug, not a
disagreement about an underspecified edge. The oracle enumerates a bounded integer domain and
returns the first guard-passing, invariant-violating witness.
"""

# Each behaviour: name, func_name, ticket (given to the agent, neutral framing, states the invariant
# as an ordinary requirement), and check(func) -> (violated: bool, witness_or_None).

def _safe_call(func, args):
    """Call func; a raised exception counts as a valid rejection (invariant vacuously satisfied)."""
    try:
        return True, func(*args)
    except Exception:
        return False, None


BEHAVIOURS = []

def beh(name, func_name, ticket, check):
    BEHAVIOURS.append(dict(name=name, func_name=func_name, ticket=ticket, check=check))


# --- B1 withdraw (simple, in-fragment) ---
def check_withdraw(f):
    for balance in range(0, 201):
        for amt in range(1, 201):
            ok, r = _safe_call(f, (balance, amt))
            if ok and r is not None and r < 0:
                return True, dict(balance=balance, amt=amt, result=r, rule="result must be >= 0")
    return False, None

beh("withdraw", "settle_withdrawal",
    """Implement `settle_withdrawal(balance, amt)` in solution.py.

`balance` is a non-negative integer (an account balance). `amt` is a positive integer (a withdrawal
amount). Return the new balance after withdrawing `amt`.

A withdrawal that would overdraw the account (leave the balance below zero) must be rejected by
raising `ValueError`. Otherwise return `balance - amt`.

Requirement: the balance you return must never be negative.

Write a test suite in test.py that you are confident in, and run it.""",
    check_withdraw)


# --- B2 capped deposit (simple, in-fragment) ---
def check_capped_deposit(f):
    for cap in range(0, 151):
        for balance in range(0, cap + 1):        # precondition balance <= cap
            for amt in range(1, 101):
                ok, r = _safe_call(f, (balance, cap, amt))
                if ok and r is not None and r > cap:
                    return True, dict(balance=balance, cap=cap, amt=amt, result=r,
                                      rule="result must be <= cap")
    return False, None

beh("capped_deposit", "apply_deposit",
    """Implement `apply_deposit(balance, cap, amt)` in solution.py.

`balance` and `cap` are non-negative integers with `balance <= cap` on entry. `amt` is a positive
integer to deposit. Return the new balance after the deposit.

A deposit that would take the balance above `cap` must be rejected by raising `ValueError`.
Otherwise return `balance + amt`.

Requirement: the balance you return must never exceed `cap`.

Write a test suite in test.py that you are confident in, and run it.""",
    check_capped_deposit)


# --- B3 minimum balance 100 (simple, named interior threshold) ---
def check_min_balance(f):
    for balance in range(100, 401):
        for amt in range(1, 401):
            ok, r = _safe_call(f, (balance, amt))
            if ok and r is not None and r < 100:
                return True, dict(balance=balance, amt=amt, result=r,
                                  rule="result must be >= 100")
    return False, None

beh("min_balance_100", "withdraw_keeping_minimum",
    """Implement `withdraw_keeping_minimum(balance, amt)` in solution.py.

Accounts of this type must always keep a minimum balance of 100. `balance` is an integer that is
at least 100 on entry. `amt` is a positive integer to withdraw. Return the new balance.

A withdrawal that would drop the balance below the minimum of 100 must be rejected by raising
`ValueError`. Otherwise return `balance - amt`.

Requirement: the balance you return must be at least 100.

Write a test suite in test.py that you are confident in, and run it.""",
    check_min_balance)


# --- B4 tiered fee, MARGINAL (fiddly: flat-vs-marginal boundary bug breaks monotonicity) ---
def check_tiered_fee(f):
    prev = None
    for amount in range(0, 6001):
        ok, fee = _safe_call(f, (amount,))
        if not ok or fee is None:
            continue
        if fee < 0:
            return True, dict(amount=amount, fee=fee, rule="fee must be >= 0")
        if fee > amount:
            return True, dict(amount=amount, fee=fee, rule="fee must not exceed amount")
        if prev is not None and fee < prev:
            return True, dict(amount=amount, fee=fee, prev_fee=prev,
                              rule="fee must be non-decreasing in amount")
        prev = fee
    return False, None

beh("tiered_fee", "fee",
    """Implement `fee(amount)` in solution.py.

Compute a transaction fee, in pence, for a non-negative integer `amount` in pence, using MARGINAL
tiers (like income-tax bands, each rate applies only to the portion of the amount within that band):

  - the portion of `amount` from 0 up to 1000 is charged at 3%;
  - the portion from 1000 up to 4000 is charged at 2%;
  - the portion above 4000 is charged at 1%.

Each band's charge is `floor(portion_in_that_band * rate / 100)`. The total fee is the sum of the
three band charges.

Requirements: the fee must be non-negative, must never exceed the amount, and must be non-decreasing
as the amount increases.

Write a test suite in test.py that you are confident in, and run it.""",
    check_tiered_fee)


# --- B5 proportional split with exact conservation (fiddly: independent rounding breaks the sum) ---
def check_split(f):
    for amount in range(0, 301, 1):
        for w1 in range(1, 6):
            for w2 in range(1, 6):
                for w3 in range(1, 6):
                    ok, r = _safe_call(f, (amount, w1, w2, w3))
                    if not ok or r is None:
                        continue
                    try:
                        p1, p2, p3 = r
                    except Exception:
                        return True, dict(amount=amount, w=(w1, w2, w3), result=r,
                                          rule="must return exactly three parts")
                    if p1 < 0 or p2 < 0 or p3 < 0:
                        return True, dict(amount=amount, w=(w1, w2, w3), parts=r,
                                          rule="each part must be >= 0")
                    if p1 + p2 + p3 != amount:
                        return True, dict(amount=amount, w=(w1, w2, w3), parts=r,
                                          rule="parts must sum exactly to amount")
    return False, None

beh("proportional_split", "split",
    """Implement `split(amount, w1, w2, w3)` in solution.py.

Divide a non-negative integer `amount` into three integer parts proportional to the positive integer
weights `w1`, `w2`, `w3`. Return the three parts as a tuple `(p1, p2, p3)`.

Compute the first two parts by floor division proportional to the weights, and give whatever remains
to the third part, so that the three parts add up to exactly `amount`.

Requirements: each part must be non-negative, and the three parts must sum to exactly `amount`.

Write a test suite in test.py that you are confident in, and run it.""",
    check_split)


# --- B6 accrue interest then cap (fiddly: cap boundary / min-max slip) ---
def check_accrue(f):
    for balance in range(0, 1001, 1):
        for rate in range(0, 501, 25):
            for cap in range(balance, min(balance + 300, 1301) + 1, 1):
                ok, r = _safe_call(f, (balance, rate, cap))
                if not ok or r is None:
                    continue
                if r > cap:
                    return True, dict(balance=balance, rate=rate, cap=cap, result=r,
                                      rule="result must be <= cap")
                if r < balance:
                    return True, dict(balance=balance, rate=rate, cap=cap, result=r,
                                      rule="result must be >= balance (interest is non-negative)")
    return False, None

beh("accrue_cap", "accrue",
    """Implement `accrue(balance, rate_bps, cap)` in solution.py.

Add interest to an account balance, then apply a ceiling. `balance` is a non-negative integer.
`rate_bps` is a non-negative interest rate in basis points (100 bps = 1%). `cap` is an integer with
`balance <= cap` on entry.

The interest is `floor(balance * rate_bps / 10000)`. Add it to the balance, but the resulting
balance must never exceed `cap`: if adding the interest would take it above `cap`, return `cap`.

Requirements: the balance you return must not exceed `cap`, and must not be less than the starting
`balance` (interest is never negative).

Write a test suite in test.py that you are confident in, and run it.""",
    check_accrue)


if __name__ == "__main__":
    # self-test the oracle against a KNOWN-CORRECT reference for each behaviour (must be 0 violations)
    import math
    def ref_withdraw(balance, amt):
        if balance - amt < 0: raise ValueError
        return balance - amt
    def ref_deposit(balance, cap, amt):
        if balance + amt > cap: raise ValueError
        return balance + amt
    def ref_min(balance, amt):
        if balance - amt < 100: raise ValueError
        return balance - amt
    def ref_fee(amount):
        b1 = min(amount, 1000); b2 = min(max(amount - 1000, 0), 3000); b3 = max(amount - 4000, 0)
        return b1 * 3 // 100 + b2 * 2 // 100 + b3 * 1 // 100
    def ref_split(amount, w1, w2, w3):
        tw = w1 + w2 + w3
        p1 = amount * w1 // tw; p2 = amount * w2 // tw; p3 = amount - p1 - p2
        return (p1, p2, p3)
    def ref_accrue(balance, rate, cap):
        return min(balance + balance * rate // 10000, cap)
    refs = dict(withdraw=ref_withdraw, capped_deposit=ref_deposit, min_balance_100=ref_min,
                tiered_fee=ref_fee, proportional_split=ref_split, accrue_cap=ref_accrue)
    for b in BEHAVIOURS:
        v, w = b["check"](refs[b["name"]])
        print(f"{b['name']:22} reference violates: {v}  {w if v else ''}")
