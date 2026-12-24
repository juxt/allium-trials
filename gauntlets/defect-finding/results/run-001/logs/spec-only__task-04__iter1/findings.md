# Findings

## 1. `fees-within-cap` can be broken by quoting several payments before any is settled

**Guarantee broken:** `Charging.fees-within-cap`. For every account `a`, `fees-paid(fees, a) <= cap(a)`.

**Cause:** `quote` works out `fee(p)` from `used(from(p))`. `used` only changes in `settle`. Quotes made before a settle therefore all see the same `used` value, and each one is capped separately against the same headroom. Nothing stops `settle` from applying a fee that was quoted against a `used` value that is now out of date.

**Steps to reproduce:**
1. Take account A with `cap = 5` and `domestic-fee = 3`. Let p1 and p2 be two payments from A in A's own currency, each with a cost above 0.
2. Run `quote(p1)`. Here `used(A) = 0`, and the headroom `5 - 0 = 5` is at least 3, so `fee(p1) = 3`.
3. Run `quote(p2)` before settling p1. `used(A)` is still 0, so `fee(p2) = 3`.
4. Run `settle(p1)`. This sends `charged(p1, A, 3)` and sets `used(A) = 3`.
5. Run `settle(p2)`. This sends `charged(p2, A, 3)` and sets `used(A) = 6`.

**Result:** `fees-paid(fees, A) = 6`, which is more than `cap(A) = 5`. The same happens with the foreign fee, or with any pair of fees whose sum is above the cap.

**Suggested fix:** Compute the capped fee in `settle`, from the current `used`. Alternatively, reserve the fee in `used` at quote time.
