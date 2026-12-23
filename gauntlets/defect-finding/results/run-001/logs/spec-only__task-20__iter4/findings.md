# Findings

## Bug 1: Credit from an earlier repayment is carried into the next repayment's allocation

**Guarantee broken:** `whole-amount-allocated`. For every allocation, fees + interest + principal + credit must equal the repayment's amount.

**Cause:** `left(l)` is per-loan state that starts at 0. `apply` adds `amount(r)` to it and subtracts what goes to fees, interest and principal. It then sets `to-credit(r) := left(loan(r))`, but it never resets `left` to 0. Any credit left over from one repayment therefore stays in `left` and is added to the next repayment on the same loan. The next allocation's `credit` includes the earlier credit as well as the new money.

**Trace:**
1. Take a loan L with fees-owed = 1, interest-owed = 0 and principal-owed = 0. Take repayments r1 with amount 2 and r2 with amount 1, both on L.
2. Apply r1. `left` becomes 0 + 2 = 2. to-fees = 1, so `left` becomes 1. to-interest = 0 and to-principal = 0. to-credit = 1. The allocation is (1, 0, 0, 1), which sums to 2 and is correct. `left(L)` remains 1.
3. Apply r2. `left` becomes 1 + 1 = 2. fees-due is now 0, so to-fees = 0, to-interest = 0 and to-principal = 0. to-credit = 2. The allocation is (0, 0, 0, 2), which sums to 2, but amount(r2) = 1.

So the credit of 1 from r1 is counted a second time, and the guarantee fails. The same thing happens whenever a loan receives a second repayment after a first one produced credit.

A second effect of the same bug: if the loan still owed something at that point, the old credit would be used to pay it down. That would make the allocation exceed the repayment's own amount. This also breaks `whole-amount-allocated`, and it would break `credit-only-when-clear` if credit were reported alongside leftover debts.
