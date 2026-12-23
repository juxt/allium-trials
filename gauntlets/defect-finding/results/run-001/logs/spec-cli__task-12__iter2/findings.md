# Findings

## Bug 1: `apply` never reduces `fees-due`, so fees can be collected repeatedly

**Guarantees broken:** `no-bucket-overpaid`. `in-order` and `credit-only-when-clear` can break too.

The last `match` in `apply` reduces `interest-due` and `principal-due`. It never reduces `fees-due`. The fees bucket therefore stays at `fees-owed(l)` after any repayment, and every later repayment on the same loan is charged the full fees again.

**Run** (one loan and two repayments, both within the `fast` sizes):
1. Loan L has fees-owed = 1, interest-owed = 0, principal-owed = 0. Repayments R1 and R2 are both on L, each with amount 1.
2. `apply(R1)` allocates fees 1, interest 0, principal 0, credit 0. `fees-due(L)` stays 1.
3. `apply(R2)` sees `left(R2) = 1 >= fees-due(L) = 1`, so it allocates fees 1 again, with no credit.
4. `fees-paid(allocations, L) = 2 > fees-owed(L) = 1`, so `no-bucket-overpaid` is violated.

R2 should have been entirely credit, since nothing is owed after R1.

A second run breaks `credit-only-when-clear`. Set fees-owed = 1 and principal-owed = 1, with R1 of amount 1 and R2 of amount 1. R2 pays fees 1 again and leaves principal unpaid. Principal stays outstanding while fees are overcharged, so the fee overpayment starves the later buckets.

I found this by reading the spec. I did not get a result from `allium-explore` to confirm it. The tool run exceeded the 120 s timeout and moved to the background, and I did not wait for its output.
