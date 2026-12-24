# Findings

## Bug 1: interest is paid before fees (breaks `in-order`)

Guarantee broken: `in-order`. Interest may be paid only once the fees are cleared.

In `Servicer.apply`, the first block allocates `to-interest` out of `left(r)`. The `to-fees` block comes second and gets only what is left. The stated order is fees, then interest, then principal. The code uses interest, then fees, then principal.

Run (1 step):
1. Take a loan with fees-owed = 1, interest-owed = 1 and principal-owed = 0. Take a repayment r of amount 1 on that loan.
2. `servicer.apply(r)` sets `to-interest = 1`, so `left = 0`. It then sets `to-fees = 0`.
3. It sends `allocated(r, l, fees 0, interest 1, principal 0, credit 0)`.
4. That event has `interest > 0`, but the fees paid before it plus `x.fees` is 0, which is not `fees-owed` (1). `in-order` is violated.

The checker's ledger (`allium-explore spec.allium --scope fast`) reports `in-order` and `servicer.in-order` as "fails" in 1 step. The other claims read "no violation within" the scope. That verdict is not a proof, and I did not check those claims beyond the scope.

Suggested fix: apply the fees block first, then interest, then principal.
