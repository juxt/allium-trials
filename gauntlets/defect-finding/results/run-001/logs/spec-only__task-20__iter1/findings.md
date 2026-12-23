# Findings

## 1. Earlier credit is counted again in later allocations (breaks `whole-amount-allocated`)

**Cause.** `Servicer.left(l)` is meant to be scratch space for one repayment. `apply` never resets it. It starts with `left(loan(r)) := left(loan(r)) + amount(r)`. It ends by subtracting the fee, interest and principal parts and setting `to-credit(r) := left(loan(r))`. The leftover stays in `left`, so a credit from one repayment is added to the next repayment on the same loan.

**Guarantee broken.** `whole-amount-allocated`. Every allocation must satisfy fees + interest + principal + credit == amount(r).

**Steps.**
1. Create a loan L with fees-owed = 1, interest-owed = 0 and principal-owed = 0.
2. Repayment r1 on L has amount 2. `left` goes 0 → 2. to-fees = 1, left = 1, to-interest = 0, to-principal = 0, and to-credit = 1. The allocation is (1, 0, 0, 1), which sums to 2. This is correct, but `left(L)` stays at 1.
3. Repayment r2 on L has amount 1. `left` goes 1 → 2. fees-due is 0, so to-fees = 0, to-interest = 0 and to-principal = 0. to-credit = 2. The allocation is (0, 0, 0, 2), which sums to 2, but amount(r2) = 1.

The credit from r1 is reported again as part of r2. The total credit sent for the loan is 3 on 3 units repaid, but r2's allocation alone claims 2 for a 1-unit repayment.

The same leak affects any later repayment on a loan that has `left` > 0. A later repayment that is not fully absorbed by fees, interest and principal can also be wrong. Because left is greater than amount(r), the reported fees, interest and principal can exceed what that repayment actually paid.
