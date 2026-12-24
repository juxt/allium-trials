# Findings

## Bug 1: fees are never reduced after being paid (breaks `no-bucket-overpaid`, also `in-order`)

In `Servicer.apply`, the final `match` (spec.allium lines 102–108) decrements `interest-due` and `principal-due`. It never decrements `fees-due`. The fee balance therefore stays at `fees-owed(l)` for the life of the loan.

**Run** (Money values 1; one Loan L with fees-owed = 1, interest-owed = 0, principal-owed = 0; two Repayments r1 and r2 on L, each with amount 1):
1. `apply(r1)`: left = 1 >= fees-due = 1, so to-fees = 1 and left = 0. Allocation (fees 1, interest 0, principal 0, credit 0). `fees-due` stays 1.
2. `apply(r2)`: `fees-due` is still 1, so to-fees = 1 again. Allocation (fees 1, ...).

`fees-paid(allocations, L)` = 2 > `fees-owed(L)` = 1. This violates `no-bucket-overpaid`.

`in-order` also fails when later repayments reach the interest. Suppose fees-owed = 1 and interest-owed = 1. After r1 pays the fee, r2 (amount 2) gets fees 1 and interest 1. The prior fees paid (1) plus x.fees (1) is 2, which is not 1, so the interest allocation breaks `in-order`.

Fix: also set `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` in the `true` branch.
