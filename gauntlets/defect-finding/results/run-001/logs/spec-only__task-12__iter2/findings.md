# Findings

## 1. `fees-due` is never reduced, so later repayments pay the same fees again

**Guarantee broken:** `no-bucket-overpaid`. The total paid to fees on a loan must not exceed `fees-owed`. `in-order` and `credit-only-when-clear` are also affected.

**Cause:** In `Servicer.apply`, the final `match` (lines 102-108) reduces `interest-due` and `principal-due` for the loan. It never reduces `fees-due`. After a repayment pays the fees, `fees-due(loan)` still holds the full original amount. Every later repayment on that loan is charged the fees again.

**Steps to reproduce:**
1. Create a loan L with `fees-owed = 1`, `interest-owed = 1` and `principal-owed = 0`.
2. Make repayment R1 of amount 1 on L. `apply` sets `to-fees = 1` and `left = 0`. It emits `allocated(R1, L, 1, 0, 0, 0)`. `fees-due` stays at 1.
3. Make repayment R2 of amount 1 on L. `left(R2) = 1 >= fees-due = 1`, so `to-fees(R2) = 1`. It emits `allocated(R2, L, 1, 0, 0, 0)`.
4. `fees-paid = 2 > fees-owed = 1`, so `no-bucket-overpaid` is violated. The interest of 1 is never paid, even though R2 was enough to pay it once the fees were cleared.

**Related violation:** Suppose `fees-owed = 1`, `interest-owed = 0` and `principal-owed = 1`. Repayment R1 of 1 clears the fees. Repayment R2 of 2 then allocates fees 1 and principal 1, so the fees are overpaid again. R2 also pays principal while the fees it was meant to clear have already been paid. The extra fees payment takes money that should have gone to principal or credit.

**Fix:** Add `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` to the `true` branch of the final `match`.
