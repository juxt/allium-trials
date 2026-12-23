# Findings

## 1. `fees-due` is never reduced, so fees can be paid more than once (breaks `no-bucket-overpaid`)

**Guarantee broken:** `no-bucket-overpaid`. For every loan, `fees-paid <= fees-owed`. The same run also breaks the stated rule that a repayment is applied to fees first and that credit is held only once everything is clear.

**Cause:** The last `match` in `Servicer.apply` (spec.allium, lines 102-108) reduces `interest-due` and `principal-due`. It never reduces `fees-due`. The state therefore keeps `fees-due(l) = fees-owed(l)` forever. Every later repayment on the same loan is charged the full fee again.

**Steps to break it:**
1. Take a loan L with `fees-owed = 1`, `interest-owed = 0` and `principal-owed = 0`.
2. Make two repayments, r1 and r2, on L, each with amount 1.
3. `apply(r1)` sets `to-fees = 1` and `left = 0`. It sends `allocated(r1, L, 1, 0, 0, 0)`. `fees-due(L)` stays 1.
4. `apply(r2)` sees `left(r2) = 1 >= fees-due(L) = 1`, so it sets `to-fees = 1`. It sends `allocated(r2, L, 1, 0, 0, 0)`.
5. `fees-paid(allocations, L) = 2 > fees-owed(L) = 1`, so `no-bucket-overpaid` fails.

The spec's own bounds are enough to reach this. `Money` goes up to 2, and there is 1 Loan and up to 2 Repayments.

**Consequence:** The overpayment also pushes money away from interest and principal. Suppose `fees-owed = 1` and `interest-owed = 1`, and r2 has amount 1. r2 pays the fee again and the interest stays unpaid. Money that should have gone to interest or principal is mis-allocated, or is never held as credit.

**Fix:** Add `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` to the `true` branch of the final `match`.
