# Findings

## 1. `Servicer.apply` pays interest before fees, which breaks `in-order`

**Guarantee broken:** `Servicing.in-order`. Interest may be paid only once the fees are cleared. The header comment says the same: fees first, then interest, then principal.

**Cause:** `apply` (spec.allium:77-92) computes `to-interest` and takes it out of `left` before it computes `to-fees`. Fees therefore get only what is left after interest.

**Trace:**
1. Take a loan with `fees-owed = 1`, `interest-owed = 1` and `principal-owed = 0`. Nothing has been paid yet.
2. A repayment `r` of amount 1 arrives, and `apply(r)` runs.
3. `left(r) = 1 >= interest-due = 1`, so `to-interest = 1` and `left = 0`.
4. `left = 0 < fees-due = 1`, so `to-fees = 0`.
5. `to-principal = 0` and `to-credit = 0`.
6. The servicer sends `allocated(r, l, fees=0, interest=1, principal=0, credit=0)`.
7. For this allocation, `x.interest > 0`, but `fees-paid(before) + x.fees = 0`, which is not `fees-owed = 1`. `in-order` is violated.

The fix is to compute fees first, then interest, then principal.
