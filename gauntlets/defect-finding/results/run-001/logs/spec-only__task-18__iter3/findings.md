# Findings

## 1. Interest is allocated before fees, which breaks `in-order`

**Guarantee broken:** `Servicing.in-order`. Interest may be paid only once the fees are cleared. The header comment says the same: fees first, then interest, then principal.

**Cause:** In `Servicer.apply`, `to-interest` is computed and deducted from `left(r)` first (lines 77-83). Only after that is `to-fees` computed from whatever is left (lines 85-92). Interest therefore takes priority over fees.

**Steps that break it:**
1. Loan L has `fees-owed` = 1, `interest-owed` = 1 and `principal-owed` = 1.
2. Repayment R on L has `amount` = 1.
3. `apply(R)` runs:
   - `left` = 1 and `interest-due` = 1, so `to-interest` = 1 and `left` becomes 0.
   - `to-fees` = `left` = 0.
   - `to-principal` = 0 and `to-credit` = 0.
4. The Servicer sends `allocated(R, L, fees=0, interest=1, principal=0, credit=0)`.
5. For this allocation x, `x.interest > 0` holds. But `fees-paid(take-before(x), L) + x.fees` = 0 + 0 = 0, and `fees-owed(L)` = 1. So `in-order` is violated.

The fees bucket stays unpaid while interest is paid. A fix is to compute and deduct `to-fees` before `to-interest`.
