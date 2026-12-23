# Findings

## 1. Credit carries over into the next repayment on the same loan (breaks `whole-amount-allocated`)

**Guarantee broken:** `whole-amount-allocated`. For every allocation, `fees + interest + principal + credit == amount(r)`.

**Cause:** In `Servicer.apply`, the per-loan state `left(l)` is never reset. Each run ends with `to-credit(r) := left(loan(r))`, so `left` keeps that credit. The next `apply` on the same loan starts with `left := left + amount(r)`. That includes the earlier credit, so the earlier credit is counted a second time.

**Steps:**
1. Take a loan L with fees-owed = 1, interest-owed = 0 and principal-owed = 0. Initially `left(L) = 0`.
2. Repayment r1 on L has amount 3. `apply(r1)` sets left = 3 and to-fees = 1, so left = 2. Interest and principal are 0. `to-credit(r1) = 2`, and `left(L)` stays at 2. The allocation is (1, 0, 0, 2), which sums to 3. This is correct.
3. Repayment r2 on L has amount 1. `apply(r2)` sets left = 2 + 1 = 3. Fees-due is now 0, so to-fees, to-interest and to-principal are all 0. `to-credit(r2) = 3`.
4. The emitted allocation is (0, 0, 0, 3), which sums to 3. But `amount(r2) = 1`, so `whole-amount-allocated` is violated. The loan is credited 2 more than was paid.

The same carry-over affects any later repayment on a loan that already holds credit. For example, it can push the carried credit into fees, interest or principal that are still owed, if those are still outstanding.

**Fix:** Use a local remainder initialised to `amount(r)` for each repayment, or set `left(loan(r)) := amount(r)` instead of adding to it.
