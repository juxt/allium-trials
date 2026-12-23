# Findings

## Bug 1: `no-empty-instalment` broken — a zero-valued final instalment

**Guarantee broken:** `no-empty-instalment` (every instalment has `m > 0`). The checker reports `no-empty-instalment` and `servicer.no-empty-instalment` as "fails (2 steps)". Other claims show "no violation within" the derived scope (1 Loan, numbers up to 1, 6 steps). I did not check wider scopes.

**Cause:** `issue` is enabled when `outstanding(l) >= payment(l)`, so it can fire when `outstanding == payment`. It leaves `outstanding = 0` and the stage `open`. `issue-last` is enabled when `outstanding <= payment`, and 0 <= payment, so it can still fire. It sends `due(l, n, outstanding(l))` with `m = 0`.

**Run** (loan with principal = payment = 1):
1. `issue(l)`: sends `due(l, 1, 1)`. `outstanding` becomes 0 and the stage stays `open`.
2. `issue-last(l)`: sends `due(l, 2, 0)`, a zero-valued instalment. It then closes the loan with `scheduled(l, 2)`.

**Fix:** make `issue` require `outstanding(l) > payment(l)`, so a payment that exactly clears the balance goes through `issue-last`. Alternatively, guard `issue-last` with `outstanding(l) > 0`.

Nothing else failed within the scope searched, so I report no other bugs.
