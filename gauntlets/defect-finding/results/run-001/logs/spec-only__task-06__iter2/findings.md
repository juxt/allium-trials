# Findings

## 1. `fees-within-cap` broken: the partial fee is set to the whole cap, not the remaining headroom

**Guarantee broken:** `Charging.fees-within-cap`. For every account, the total fees paid must be at most `cap(a)`.

**Where:** `Pricing.quote`, in both `false ->` branches (`fee(p) := cap(from(p))`, spec lines 76 and 81).

When the remaining headroom `cap - used` is smaller than the fee, the fee should be `cap - used`. The spec charges `cap` instead. That is only correct when `used` is 0. The spec's header says further payments are "charged only what is left under" the cap.

**Steps to break it:**
1. Take account A with `cap = 5`, `domestic-fee = 4`, and `ccy = home`.
2. Create payments p1 and p2, both from A, in A's currency, each with a positive cost.
3. Run `quote(p1)`. Then `stage = new` and `cap >= used` (5 >= 0). Headroom is 5, which is at least 4, so `fee(p1) = 4`. Now `used(A) = 4`.
4. Run `quote(p2)`. Then `cap >= used` (5 >= 4), so the guard passes. Headroom is 1, which is less than 4, so `fee(p2) := cap(A) = 5`. Now `used(A) = 9`.
5. Run `settle(p1)` and `settle(p2)`. This sends `charged(p1, A, 4)` and `charged(p2, A, 5)`.
6. `fees-paid(fees, A) = 9 > cap(A) = 5`.

The fee for p2 also exceeds `domestic-fee(A)`, which is 4. So `domestic-pays-at-most-domestic-fee` fails in the same run. A foreign payment fails `foreign-pays-at-most-foreign-fee` in the same way.

**Fix:** use `cap(from(p)) - used(from(p))` as the fee in both `false` branches.
