# Findings

## Bug 1: leftover credit is carried into the next repayment (breaks `whole-amount-allocated`)

Guarantee broken: `whole-amount-allocated`. For every allocation,
`fees + interest + principal + credit == amount(r)`.

Cause: the `left(l)` state is per loan and is never reset. `apply` runs
`left(loan(r)) := left(loan(r)) + amount(r)`, and it ends with
`to-credit(r) := left(loan(r))`. Credit from an earlier repayment on the same
loan therefore stays in `left`. It is added to the next repayment's amount and
reported again as that repayment's credit.

Run (found by reading the spec; I did not confirm it with the checker, whose
searches timed out here):
1. One loan L owes fees 0, interest 0 and principal 1. Repayments r1 (amount 2)
   and r2 (amount 1) are both on L.
2. `apply(r1)`:
   - left = 0 + 2 = 2.
   - to-fees = 0 and to-interest = 0, so left stays 2.
   - to-principal = 1, so left = 1.
   - to-credit = 1.
   - The allocation is (r1, L, 0, 0, 1, 1). The sum is 2, which equals the amount, so this one is correct.
3. `apply(r2)`:
   - left = 1 + 1 = 2.
   - Nothing is due, so fees, interest and principal are all 0.
   - to-credit = 2.
   - The allocation is (r2, L, 0, 0, 0, 2). The sum is 2, but amount(r2) is 1.

`whole-amount-allocated` fails. Credit of 1 is created that nobody paid. The
bug needs two repayments on one loan, with the first leaving credit.

The fix is to set `left` to `amount(r)` instead of adding to it, or to reset
`left` to 0 after `to-credit` is recorded.
