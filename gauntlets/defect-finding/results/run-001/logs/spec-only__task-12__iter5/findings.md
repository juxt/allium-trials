# Findings

## Bug 1: `fees-due` is never reduced, so fees can be paid more than once

**Guarantees broken:** `no-bucket-overpaid` and `in-order`.

**Cause:** The `apply` action reduces `interest-due(loan(r))` and `principal-due(loan(r))` (spec lines 105-106). It never reduces `fees-due(loan(r))`. The fee balance stays at `fees-owed` after every repayment.

**Run:**
1. Take a loan L with fees-owed = 1, interest-owed = 0 and principal-owed = 1.
2. Two repayments, r1 and r2, are made on L, each with amount 1.
3. Apply r1. `left` (1) is at least `fees-due` (1), so to-fees = 1. Nothing is left over, so the allocation is (fees 1, interest 0, principal 0, credit 0). `fees-due` stays 1.
4. Apply r2. `fees-due` is still 1, so to-fees = 1 again. The allocation is (fees 1, 0, 0, 0). The principal gets nothing.

**Result:**
- `fees-paid(allocations, L)` = 2, which is more than `fees-owed(L)` = 1. This violates `no-bucket-overpaid`.
- The principal is still unpaid while a second fee payment was taken. The fee payment goes beyond the fees owed, and the repayment amount that should have gone to interest or principal is lost to the fee bucket.
- `in-order` is also violated by a later repayment that pays interest or principal. For r2 with x.interest > 0, `fees-paid(before) + x.fees` = 2, which is not equal to `fees-owed` = 1.
