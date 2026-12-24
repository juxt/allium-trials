# Findings

## 1. `fees-due` is never reduced, so fees can be paid more than once

**Guarantee broken:** `no-bucket-overpaid`. `in-order` and `credit-only-when-clear` are also affected.

**Where:** The `apply` action in `Servicer`, the final `match` at lines 102-108. It reduces `interest-due` and `principal-due`. It never reduces `fees-due`.

**Trace:**
1. Take a loan L with `fees-owed = 1`, `interest-owed = 0` and `principal-owed = 5`. Make two repayments, r1 and r2, both on L. Each has amount 1.
2. `apply(r1)`: `left = 1 >= fees-due = 1`, so `to-fees = 1` and `left = 0`. The other buckets get 0. The allocation is `allocated(r1, L, 1, 0, 0, 0)`. `fees-due(L)` stays at 1 because it is never decremented.
3. `apply(r2)`: `fees-due(L)` is still 1, so `to-fees(r2) = 1`. The allocation is `allocated(r2, L, 1, 0, 0, 0)`.
4. `fees-paid(allocations, L) = 2`, which is more than `fees-owed(L) = 1`. This breaks `no-bucket-overpaid`.

**Knock-on effects:**
- Fees keep absorbing money that should go to interest and principal. This breaks the priority intent of `in-order`.
- Take a loan with `fees-owed = 1`, `interest-owed = 1` and `principal-owed = 0`. Two repayments of 1 each both go entirely to fees. Interest is never paid, and no credit is produced.

**Fix:** Add `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` to the `true` branch at lines 105-106.
