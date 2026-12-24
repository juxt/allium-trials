# Findings

## Bug 1: `left` carries earlier credit into later repayments (breaks `whole-amount-allocated`)

`Servicer.apply` begins with `left(loan) := left(loan) + amount(r)`. Nothing ever resets `left`.
The final `to-credit(r) := left(loan(r))` leaves the unspent remainder in `left`, so the credit of
one repayment is added again to the next repayment on the same loan.

Guarantee broken: `whole-amount-allocated` (fees + interest + principal + credit == amount(r)).

Steps:
1. Take a loan with fees-owed = interest-owed = principal-owed = 0. Any loan that an earlier repayment has fully cleared works the same way.
2. Repayment r1 on the loan has amount 1. `apply(r1)` sends allocated(r1, l, 0, 0, 0, credit=1). `left` is now 1.
3. Repayment r2 on the same loan has amount 1. `apply(r2)` sets `left` = 1 + 1 = 2, so it sends allocated(r2, l, 0, 0, 0, credit=2).
4. For r2 the sum is 2, but amount(r2) is 1, so the guarantee fails. Credit is double-counted.

I found this by reading the spec. I did not get a confirming run from `allium-explore`, because
the runs I started exceeded the time limit.
