# Findings

## Bug 1: the fee is not clamped to the remaining cap (one root cause, three guarantees broken)

In `Pricing.quote`, when the remaining headroom is smaller than the fee, the fallback is
`fee(p) := cap(from(p))`. It should be `cap(from(p)) - used(from(p))`. That is the "what is left under
the cap" the header comment describes. Once the account has already used part of its cap, the payment
is charged the whole cap instead of the remainder. `used` then grows past `cap`.
The guard `cap >= used` does not stop this. It lets a quote through when `used == cap`, so the
fallback charges a full cap again.

### Guarantee broken: `fees-within-cap` (also `production.fees-within-cap`)
Checker counterexample, 4 steps:
- Account a1 has cap 1, domestic-fee 1, and currency c1. Payments p1 and p2 are both from a1 in c1, with cost 1.
1. `quote(p1)`: headroom 1 >= 1, so fee(p1) = 1 and used = 1.
2. `quote(p2)`: headroom 0 < 1, so fee(p2) := cap = 1 (it should be 0), and used = 2.
3. `settle(p2)` sends fee 1 for a1.
4. `settle(p1)` sends fee 1 for a1.

a1 has paid 2 in fees against a cap of 1.

### Guarantee broken: `domestic-pays-at-most-domestic-fee` (also `production.` version)
Checker counterexample, 3 steps:
- a1 has cap 3, domestic-fee 2, foreign-fee 1. p1 and p2 are domestic, with cost 1.
1. `quote(p1)`: fee 2, used 2.
2. `quote(p2)`: headroom 1 < 2, so fee := cap = 3.
3. `settle(p2)` charges a domestic fee of 3, which is more than the domestic fee of 2.

### Guarantee broken: `foreign-pays-at-most-foreign-fee` (also `production.` version)
Checker counterexample, 3 steps:
- a1 has cap 2, domestic-fee 2, foreign-fee 1. p1 is domestic. p2 is in another currency. Both have cost 1.
1. `quote(p1)`: fee 2, used 2.
2. `quote(p2)`: headroom 0 < 1, so fee := cap = 2.
3. `settle(p2)` charges a foreign fee of 2, which is more than the foreign fee of 1.

## Fix
Use `fee(p) := cap(from(p)) - used(from(p))` in both fallback arms.

## Not found
`one-fee-per-payment` and `debit-is-cost-and-fee` showed no violation within the scope searched
(2 of each type, numbers up to 3, 8 steps). They are not proved for every size.
