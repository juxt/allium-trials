# Findings

## 1. `fees-within-cap` broken: fee is quoted against `used`, but `used` only changes at settle

**Guarantee broken:** `Charging.fees-within-cap`. For every account, the total of its fees must be at most `cap(a)`.

**Cause:** `quote` works out the remaining headroom as `cap - used` and sets `fee(p)` from it. `used` only grows in `settle`. Several payments from one account can therefore be quoted before any of them settles. Each one sees the same headroom, and each gets a full fee.

**Steps:**
1. Account A has `cap = 5`, `domestic-fee = 3`, and `used = 0`.
2. Payments p1 and p2 are both from A, in A's own currency, and both are in stage `new`.
3. Run `quote(p1)`. Headroom is 5 - 0 = 5, which is at least 3, so `fee(p1) = 3`.
4. Run `quote(p2)` before p1 settles. `used(A)` is still 0, so `fee(p2) = 3`.
5. Run `settle(p1)`. This sends `charged(p1, A, 3)` and sets `used(A) = 3`.
6. Run `settle(p2)`. This sends `charged(p2, A, 3)` and sets `used(A) = 6`.

`fees-paid(fees, A) = 6`, which is more than `cap(A) = 5`.

The same run works with the foreign fee. `settle` never rechecks or clamps the fee against the current `used`.

**Fix:** compute the fee at settle time. Alternatively, reserve the fee in `used` when quoting.
