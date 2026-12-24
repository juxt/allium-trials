# Findings

## Bug 1: `fees-due` is never reduced, so fees are charged again on every later repayment

**Guarantees broken:** `no-bucket-overpaid`. Depending on the amounts, `in-order` and `whole-amount-allocated`'s intent (each unit lands in the right place) can break too.

**Where:** In `Servicer.apply` (spec.allium:102-108), the update branch reduces `interest-due` and `principal-due`. It never does `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)`.

**Trace:**
1. Take a loan L with `fees-owed = 1`, `interest-owed = 0` and `principal-owed = 0`.
2. Repayment r1 on L has amount 1. `apply(r1)` sets `to-fees = 1` and `left = 0`. It sends `allocated(r1, L, 1, 0, 0, 0)`. `fees-due(L)` stays 1.
3. Repayment r2 on L has amount 1. `apply(r2)` sees `left(1) >= fees-due(1)` as true, so `to-fees(r2) = 1`. It sends `allocated(r2, L, 1, 0, 0, 0)`.
4. `fees-paid(allocations, L) = 2`, which is more than `fees-owed(L) = 1`. This violates `no-bucket-overpaid`.

**Effect on the other guarantees:** The leftover should be credit, and it is charged as fees instead. If interest is owed, the same flaw lets later repayments divert money to fees before reaching interest. A later repayment also fails `in-order` and `credit-only-when-clear`.

**Fix:** Add `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` to the true branch.
