# Findings

Ran `allium-explore spec.allium` on the derived scope: 1 Loan, 1 Repayment, numbers up to 1, runs up to 6 steps. There is no `libraries/` directory, and the spec has no imports. The ledger printed `fails` (1 step) for `in-order` and `servicer.in-order`. The other claims read "no violation within". These are searches, not proofs.

## Bug 1: `in-order` fails. Interest is paid before fees.

**Guarantee broken:** `Servicing.in-order`. Interest is paid only once the fees are cleared, and principal only once the interest is. This also breaks the header promise of "fees first, then interest, then principal".

**Cause:** In `Servicer.apply`, the steps run in this order:
1. The interest share is taken from `left(r)`.
2. The fees share is taken from what remains.
3. The principal share is taken from what remains.

Fees therefore get only the money left after interest, so the order is interest, fees, principal. The guard `fees-due >= to-fees and ...` on the final match is always true. It does not reorder anything.

**Run (1 step):**
1. The loan has fees-owed = 1 and interest-owed ≥ 1. Take interest-owed = 1.
2. A repayment `r` has amount 1.
3. `apply(r)` sets to-interest = min(1, 1) = 1 and left = 0.
4. Fees then get to-fees = 0.
5. It sends `allocated(r, l, fees 0, interest 1, principal 0, credit 0)`.
6. For this event, `x.interest > 0`, but `fees-paid(before x) + x.fees = 0 ≠ fees-owed = 1`. `in-order` is violated.

The checker's counterexample is a 1-step run of `servicer.apply` with the branch `left >= interest-due`, `not (left >= fees-due)`. I did not read the exact world values it printed.

**Fix:** Allocate fees first, then interest, then principal. The same ordering error is why `servicer.in-order` also fails.

## Not reported

The other claims (`applied-once`, `whole-amount-allocated`, `no-bucket-overpaid`, `credit-only-when-clear`) read "no violation within" at this small scope. I found no run that breaks them, but none is proved for every size.
