# Findings

## Bug: the "remainder under the cap" branch of `Pricing.quote` charges the whole cap, not what is left

In both `false ->` arms of `quote`, the fee is set to `cap(from(p))`. The spec says it should be
`cap(from(p)) - used(from(p))`. `used` is then increased by that wrong amount.
A payment that hits the cap after earlier fees therefore pays far too much.

Guarantees broken (confirmed by `allium-explore spec.allium --size Payment=2 --size Currency=2 --numbers 2 --steps 8`):

### 1. `fees-within-cap` (also `production.fees-within-cap`)
Run, with a1 (cap 1, domestic-fee 1), p1 and p2 both from a1 in a1's currency, cost 1:
1. `quote(p1)`: remaining 1 >= 1, so fee(p1) = 1 and used = 1.
2. `quote(p2)`: guard `cap >= used` holds (1 >= 1) but remaining 0 < 1, so fee(p2) := cap = 1 (should be 0).
3. `settle(p2)`, then 4. `settle(p1)`: two fees of 1 are charged.
Total fees paid by a1 = 2 > cap 1.

### 2. `domestic-pays-at-most-domestic-fee` (also the `production.` copy)
Run, with a1 (cap 2, domestic-fee 1, foreign-fee 2), p1 domestic, p2 foreign:
1. `quote(p2)`: foreign fee 2 fits, used = 2.
2. `quote(p1)`: remaining 0 < domestic-fee 1, so fee(p1) := cap = 2.
3. `settle(p1)`: a domestic payment is charged 2 > domestic-fee 1.

### 3. `foreign-pays-at-most-foreign-fee` (also the `production.` copy)
The checker reports a 3-step counterexample of the same kind. A foreign payment that hits the cap is charged
`cap` when `cap > foreign-fee`. This needs an earlier fee to have used some of the cap, and a `cap` larger
than `foreign-fee` (for example, an earlier fee leaves less than `foreign-fee` under the cap).
I did not read the foreign counterexample in full.

## Fix
Use `cap(from(p)) - used(from(p))` in both `false ->` arms. The guard `cap >= used` makes the natural-number
subtraction safe.

## Checked, no violation found
`one-fee-per-payment` and `debit-is-cost-and-fee`: no violation within scope (2 currencies, 2 accounts, 2 payments,
numbers up to 2, 8 steps). The tool gave no proof, so these are not proved.
