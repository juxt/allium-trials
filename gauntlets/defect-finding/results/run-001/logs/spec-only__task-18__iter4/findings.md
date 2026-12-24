# Findings

## 1. `Servicer.apply` pays interest before fees, which breaks `in-order`

**Guarantee broken:** `Servicing.in-order`. It says interest is paid only once the fees are cleared. The file's header comment says the same: fees first, then interest, then principal.

**Cause:** `apply` (spec.allium lines 77–92) sets `to-interest` and takes it out of `left(r)` before it sets `to-fees`. Fees only get what is left after interest. The correct order is fees, then interest, then principal.

**Steps that break it:**
1. Let `loan` be a Loan with `fees-owed = 1`, `interest-owed = 1` and `principal-owed = 0`.
2. Submit a Repayment `r` on `loan` with `amount = 1`.
3. Run `apply(r)`:
   - `left = 1` and `interest-due = 1`, so `to-interest = 1` and `left = 0`.
   - `left (0) >= fees-due (1)` is false, so `to-fees = 0`.
   - `to-principal = 0` and `to-credit = 0`.
4. The sent allocation is `allocated(r, loan, fees=0, interest=1, principal=0, credit=0)`.
5. For this allocation `x`, `x.interest > 0`. But `fees-paid(take-before(x), loan) + x.fees = 0 + 0 = 0`, which is not `fees-owed = 1`. So `in-order` fails.

`whole-amount-allocated` and `no-bucket-overpaid` still hold in this run. Only the ordering guarantee is broken.
