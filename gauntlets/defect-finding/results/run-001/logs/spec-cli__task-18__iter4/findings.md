# Findings

## Bug: repayment is applied to interest before fees (breaks `in-order`)

Guarantee broken: `Servicing.in-order` ("interest is paid only once the fees are cleared"). The header comment says repayments go to fees, then interest, then principal.

Cause: in `Servicer.apply`, `to-interest` is computed first and deducted from `left(r)`. `to-fees` is computed from whatever remains. Fees therefore get only the leftover after interest.

Run:
1. A loan L has fees-owed 1, interest-owed 1 and principal-owed 0 (or any positive value).
2. A repayment r for L has amount 1.
3. `apply(r)` sets `to-interest = 1` and `left = 0`. It then sets `to-fees = 0` and `to-principal = 0`.
4. It sends `allocated(r, L, fees 0, interest 1, principal 0, credit 0)`.
5. For this allocation, `interest > 0`. But `fees-paid(before) + fees = 0`, which is not `fees-owed = 1`. `in-order` fails.

The same ordering error breaks `in-order` for principal. With a larger amount, interest is paid while fees are still owed.

`allium-explore spec.allium --size 2 --numbers 3 --steps 8` confirms it: `in-order` and `servicer.in-order` fail with a 1-step counterexample. The other guarantees show no violation within that scope.

Fix: compute `to-fees` first and deduct it from `left`. Then do the same for interest, then for principal.
