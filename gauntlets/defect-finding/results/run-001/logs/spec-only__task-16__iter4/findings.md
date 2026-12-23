# Findings

## 1. Zero-value final instalment when the principal is an exact multiple of the payment

**Guarantee broken:** `no-empty-instalment` (every instalment has `m > 0`).

**Cause:** The guards on `issue` (`outstanding(l) >= payment(l)`) and `issue-last` (`outstanding(l) <= payment(l)`) both hold when `outstanding(l) == payment(l)`. `issue` doesn't close the schedule, so it leaves `stage(l) == open` with `outstanding(l) == 0`. The guard on `issue-last` then still holds, because `0 <= payment(l)`.

**Trace:**
1. Take a loan with `principal = 2` and `payment = 1`. Both are positive, so the loan is valid.
2. Run `issue(l)`. Here `outstanding = 2 >= 1`, so it sends `due(l, 1, 1)`. Now `outstanding = 1`.
3. Run `issue(l)` again. Here `outstanding = 1 >= 1`, so it sends `due(l, 2, 1)`. Now `outstanding = 0` and `stage` is still `open`.
4. Run `issue-last(l)`. Here `stage == open` and `0 <= 1`, so it sends `due(l, 3, 0)`. It then sets `stage` to `closed` and sends `scheduled(l, 3)`.

The instalment `due(l, 3, 0)` has `m = 0`, which violates `no-empty-instalment`.

The same thing happens with `principal = payment = 1`. `issue` fires once, and then `issue-last` sends a zero instalment.

Choosing `issue-last` at step 3 (when `outstanding == payment`) avoids the problem. The spec doesn't force that choice, because both actions are enabled.

**Fix:** Make the guards disjoint. For example, use `outstanding(l) > payment(l)` in `issue`. Alternatively, have `issue` close the schedule when it reaches zero.
