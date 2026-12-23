# Findings

## Bug 1: Capped fee uses the whole cap, not the remaining headroom

**Guarantees broken:** `fees-within-cap`. Depending on the fees, `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee` can break too.

**Where:** `Pricing.quote`. In the `false` branches (`spec.allium:76` and `:81`), the fee is set to `cap(from(p))`. The stated rule is that a payment is charged only what is left under the cap, which is `cap - used`.

**Steps:**
1. Account `A` has `ccy = home`, `cap = 5`, `domestic-fee = 3`.
2. Payments `p1` and `p2` are both from `A`, in `home` currency, with cost > 0.
3. `quote(p1)`: `stage = new` and `cap >= used` (5 >= 0). The remaining headroom is 5, which is at least 3, so `fee(p1) = 3` and `used = 3`.
4. `quote(p2)`: the guard holds (5 >= 3). The remaining headroom is 2, which is less than 3, so the `false` branch sets `fee(p2) = cap = 5`. Now `used = 8`.
5. `settle(p1)` and `settle(p2)` send `charged(p1, A, 3)` and `charged(p2, A, 5)`.

**Result:**
- `fees-paid(fees, A) = 8 > cap(A) = 5`, which breaks `fees-within-cap`.
- `charged(p2, A, 5)` exceeds `domestic-fee(A) = 3`, which breaks `domestic-pays-at-most-domestic-fee`.
- The foreign case works the same way with `foreign-fee`.

**Edge case:** when `used == cap`, the guard still passes. The headroom is 0, so the fee is again set to `cap`, and a full cap is charged on top of a cap already used up.

The fix is to set `fee(p) := cap(from(p)) - used(from(p))` in both `false` branches.
