# Findings

## Bug 1: fees are never reduced, so later repayments pay the same fees again

**Guarantee broken:** `no-bucket-overpaid` (fees-paid <= fees-owed). `in-order` and `credit-only-when-clear` are also affected (see below).

**Cause:** the last `match` of `Servicer.apply` (spec.allium lines 102-108) reduces `interest-due` and `principal-due`. It never reduces `fees-due`. Every repayment on a loan is therefore charged against the full original fees.

**Run** (one Loan, two Repayments, numbers up to 1):
1. Loan L has fees-owed = 1, interest-owed = 0, principal-owed = 0. Repayments R1 and R2 are both on L, each with amount 1.
2. `apply(R1)`: left = 1 >= fees-due = 1, so to-fees = 1 and left = 0. Interest, principal and credit are 0. `fees-due(L)` stays 1. Allocation (R1, L, 1, 0, 0, 0) is sent.
3. `apply(R2)`: `fees-due(L)` is still 1, so to-fees = 1 again. Allocation (R2, L, 1, 0, 0, 0) is sent.
4. `fees-paid(allocations, L)` = 2 > `fees-owed(L)` = 1, so `no-bucket-overpaid` fails.

**Knock-on effects.** The same stale `fees-due` also breaks the ordering guarantees:
- With fees-owed = 1 and interest-owed = 1, R1 = 1 pays the fees. R2 = 1 then pays fees again and no interest, although the fees were already cleared.
- `in-order` breaks when a later repayment is large enough to reach the interest. The check `fees-paid(before) + x.fees == fees-owed` fails because fees were already fully paid and the allocation still takes fees.

**Fix:** also set `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` in the `true` arm.

## Verification status
I found this by reading the spec. I did not get a checker verdict, because `allium-explore` timed out at every scope I tried. I traced the run by hand against the spec's actions, and I'm confident of it.
