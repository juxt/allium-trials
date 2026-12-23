# Findings

## 1. `in-order` broken: `apply` pays interest before fees

Guarantee broken: `Servicing.in-order` ("Interest is paid only once the fees are cleared"). The contract and the header comment say the order is fees, then interest, then principal.

In `Servicer.apply`, the interest block runs first and takes from `left(r)`. The fees block runs second and only gets what interest left over.

Steps to reproduce:
1. Take a loan with fees-owed = 1, interest-owed = 1 and principal-owed = 0 (or any value).
2. Create a repayment r of amount 1 on that loan.
3. Run `apply(r)`.
   - `to-interest` = 1 (because `left` 1 >= `interest-due` 1), so `left` becomes 0.
   - `to-fees` = 0.
4. The result is `allocated(r, l, fees=0, interest=1, principal=0, credit=0)`.
5. For this event, `x.interest > 0`, but `fees-paid(before) + x.fees` = 0, which does not equal `fees-owed` = 1. `in-order` fails.

Fix: compute `to-fees` and reduce `left` first, then do the same for interest, then principal.

I did not get a checker run to finish within the time limit. This finding comes from reading the spec.
