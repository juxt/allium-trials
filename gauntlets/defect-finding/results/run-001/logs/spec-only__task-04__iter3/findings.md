# Findings

## 1. Fee cap can be exceeded: `used` is updated at settle, but the fee is computed at quote

**Guarantee broken:** `fees-within-cap` (for every account, the sum of fees charged is at most `cap(a)`). The header comment says the same: once the cap is reached, further payments are charged only what is left under it.

**Cause:** `quote` computes `fee(p)` from `cap(from(p)) - used(from(p))`. `used` only changes in `settle`. Several payments from the same account can therefore be quoted against the same `used` value before any of them settles. Nothing reserves the quoted fee.

**Steps:**
1. Account `A` has `cap = 5`, `domestic-fee = 3`, and `used(A) = 0`.
2. Payments `p1` and `p2` are both from `A`, in `A`'s currency, and both have stage `new`.
3. `quote(p1)`: remaining is 5 - 0 = 5, which is at least 3, so `fee(p1) = 3`.
4. `quote(p2)`: `used(A)` is still 0, so `fee(p2) = 3`.
5. `settle(p1)` sends `charged(p1, A, 3)` and sets `used(A) = 3`.
6. `settle(p2)` sends `charged(p2, A, 3)` and sets `used(A) = 6`.

The `fees` sequence now sums to 6 for `A`, which is above `cap(A) = 5`. `fees-within-cap` is false.

**Fix direction:** reserve the fee at quote time (update `used` there), or recompute the fee against current `used` in `settle`.
