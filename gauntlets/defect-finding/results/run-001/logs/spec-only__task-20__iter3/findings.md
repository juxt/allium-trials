# Findings

## 1. Credit from earlier repayments is re-counted in later allocations (breaks `whole-amount-allocated`)

**Guarantee broken:** `whole-amount-allocated`. For every allocation, fees + interest + principal + credit must equal `amount(x.r)`.

**Cause:** `left(l)` is per-loan state, and `apply` never resets it. The last step of `apply` sets `to-credit(r) := left(loan(r))`. That leaves the credit sitting in `left(loan(r))`. The next repayment on the same loan starts with `left := left + amount(r)`, so it includes the previous credit. Fees, interest and principal are already cleared at that point, so the whole carried-over balance plus the new amount ends up in `to-credit(r)`.

**Trace:**
1. Loan L has fees-owed 0, interest-owed 0, principal-owed 1.
2. Repayment r1 on L has amount 2. Apply r1:
   - `left` becomes 2.
   - `to-fees` is 0, `to-interest` is 0 and `to-principal` is 1. `left` becomes 1.
   - `to-credit` is 1.
   - The allocation is (0, 0, 1, 1), which sums to 2, so it is correct.
   - `left(L)` stays at 1.
3. Repayment r2 on L has amount 1. Apply r2:
   - `left` becomes 1 + 1 = 2.
   - `to-fees`, `to-interest` and `to-principal` are all 0 (the dues are 0).
   - `to-credit` is 2.
   - The allocation is (0, 0, 0, 2), which sums to 2. `amount(r2)` is 1.

The guarantee fails. The system has invented 1 unit of credit, because r1's credit is counted again in r2's allocation.
