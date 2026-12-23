# Findings

Found by reading the spec. `allium-explore` did not finish within my time limits at any scope I tried, so the checker has not confirmed this.

## 1. Earlier credit is counted again in a later repayment's credit (breaks `whole-amount-allocated`)

**Guarantee broken:** `whole-amount-allocated`. For every allocation, fees + interest + principal + credit must equal `amount(r)`.

**Cause:** `apply` does `left(loan(r)) := left(loan(r)) + amount(r)`. `left(l)` is never reset, so any credit from an earlier repayment stays in it. After the waterfall, `to-credit(r) := left(loan(r))` records the old credit as well as the new remainder. Nothing ever subtracts the credit once it has been recorded.

**Run:**
1. Take a loan with fees-owed = 0, interest-owed = 0 and principal-owed = 0. Take two repayments r1 and r2 on it, each with amount 1.
2. Apply r1. `left` becomes 1, every bucket gets 0, and `to-credit(r1)` = 1. The allocation sums to 1, which is correct. `left` stays at 1.
3. Apply r2. `left` becomes 1 + 1 = 2, every bucket gets 0, and `to-credit(r2)` = 2. The allocation sums to 2, but `amount(r2)` = 1.

The same thing happens when the loan is cleared partway through: r1 pays off the loan and leaves a remainder, and r2 then reports that remainder plus its own amount as credit.

**Fix:** use a per-repayment remainder, or set `left(l) := 0` after recording the credit.
