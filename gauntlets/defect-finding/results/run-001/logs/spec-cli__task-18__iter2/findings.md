# Findings

## Bug: repayments are applied to interest before fees (breaks `in-order`)

Guarantee broken: `Servicing.in-order` ("Interest is paid only once the fees are cleared"). The header comment says fees come first, then interest, then principal.

Cause: in `Servicer.apply`, the first block computes `to-interest(r)` from `left(r)`. Only then does the action compute `to-fees(r)` from what is left. Interest is therefore taken before fees.

Steps that break it:
1. Take one Loan with fees-owed = 1, interest-owed = 1 and principal-owed = 0. Take one Repayment of that loan with amount 1.
2. Run `apply(r)`.
   - `left >= interest-due` (1 >= 1), so `to-interest = 1` and `left = 0`.
   - `to-fees = 0` and `to-principal = 0`.
3. The sent `allocated(r, l, fees 0, interest 1, principal 0, credit 0)` has `interest > 0`. But `fees-paid(before) + fees = 0`, and that is not equal to `fees-owed = 1`. So `in-order` fails.

Confirmed by `allium-explore spec.allium --size 2 --numbers 2 --steps 8`: `in-order` and `servicer.in-order` fail with a 1-step counterexample. The other claims show no violation within that scope.

I found no other bugs I am confident of. Each `to-*` amount is capped by the matching due amount, and `left` never goes negative. Whatever is left becomes credit, so `whole-amount-allocated`, `applied-once` and `no-bucket-overpaid` hold.
