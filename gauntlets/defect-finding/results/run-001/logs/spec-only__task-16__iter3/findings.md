# Findings

## 1. Zero-value final instalment when principal is an exact multiple of payment

**Guarantee broken:** `no-empty-instalment` (every instalment has `m > 0`), in `Schedules` and therefore in `Servicer` and `Book`.

**Cause:** The guards of `issue` (`outstanding(l) >= payment(l)`) and `issue-last` (`outstanding(l) <= payment(l)`) both hold when `outstanding(l) == payment(l)`. `issue` leaves the stage `open` with `outstanding(l) == 0`. `issue-last` is then still enabled, because `0 <= payment(l)`. It sends `due(l, n, 0)`.

**Trace:**
1. Take a loan with `principal = 2` and `payment = 2`. Initially `outstanding = 2`, `issued = 0` and `stage = open`.
2. Fire `issue`. The guard `2 >= 2` holds. It sends `due(l, 1, 2)`, and now `outstanding = 0`, `issued = 1` and `stage = open`.
3. Fire `issue-last`. The guard `stage == open and 0 <= 2` holds. It sends `due(l, 2, 0)`, then closes the loan and sends `scheduled(l, 2)`.
4. The instalment with `m = 0` violates `no-empty-instalment`.

The other guarantees still hold in this run. The total is 2, which equals the principal, and the count is 2, which matches. The empty instalment is therefore the only violation.

**Fix:** Make the guards disjoint. For example, use `outstanding(l) > payment(l)` in `issue`. Then at `outstanding == payment` only `issue-last` fires, and it sends one full-payment final instalment.
