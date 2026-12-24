# Findings

## 1. `apply` pays interest before fees, which breaks `in-order`

**Guarantee broken:** `Servicing.in-order`. Interest may be paid only once the fees are cleared. The header comment says repayments go to fees, then interest, then principal.

**Cause:** `Servicer.apply` (spec.allium, lines 77-92) works out `to-interest` and takes it out of `left` before it works out `to-fees`. Interest therefore gets first claim on the repayment, and fees get only what is left.

**Steps that break it:**
1. Take a loan L with `fees-owed = 1`, `interest-owed = 1` and `principal-owed = 0`.
2. Make a repayment R with `loan = L` and `amount = 1`.
3. Run `apply(R)`.
   - `left = 1 >= interest-due = 1`, so `to-interest = 1` and `left = 0`.
   - `left = 0 < fees-due = 1`, so `to-fees = 0`.
   - `to-principal = 0` and `to-credit = 0`.
4. The servicer sends `allocated(R, L, fees=0, interest=1, principal=0, credit=0)`.
5. For this allocation `x.interest > 0`, but the fees paid before it plus `x.fees` come to 0. That is not `fees-owed(L) = 1`, so `in-order` is false.

A larger amount also breaks it. With fees 5, interest 5 and amount 7, interest gets 5 and fees get 2. Interest is paid while 3 of fees are still owed.

**Fix:** compute `to-fees` and reduce `left` first, then do the same for interest, then principal.
