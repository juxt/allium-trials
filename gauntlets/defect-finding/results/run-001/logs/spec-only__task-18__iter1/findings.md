# Findings

## Bug 1: `Servicer.apply` allocates to interest before fees, which breaks `in-order`

**Guarantee broken:** `Servicing.in-order`. Interest may be paid only once fees are cleared. The spec header also says repayments go to fees first, then interest, then principal.

**Cause:** In `apply` (spec.allium, lines 77-92), `to-interest` is computed and deducted from `left(r)` before `to-fees` is computed. Fees only get what is left after interest. The correct order is fees, then interest, then principal.

**Steps that break it:**
1. Create a Loan L with fees-owed = 1, interest-owed = 1 and principal-owed = 0.
2. Create a Repayment r on L with amount 1.
3. Run `apply(r)`:
   - `left(r)` = 1 and `interest-due` = 1, so `to-interest` = 1 and `left` becomes 0.
   - `left` = 0, so `to-fees` = 0.
   - `to-principal` = 0 and `to-credit` = 0.
   - The servicer sends `allocated(r, L, fees=0, interest=1, principal=0, credit=0)`.
4. `in-order` requires that `x.interest > 0` implies `fees-paid(before x) + x.fees == fees-owed(L)`. Here that is 0 + 0 == 1, which is false.

The other guarantees hold on this run: the amounts sum to 1, and no bucket is overpaid. Only the ordering is violated.
