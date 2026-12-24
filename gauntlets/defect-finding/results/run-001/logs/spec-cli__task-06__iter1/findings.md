# Findings

All three bugs share one root cause: in `Pricing.quote`, when the room left under the cap is smaller than the normal fee, both fallback branches set `fee(p) := cap(from(p))`. They should set `cap - used`, which is what the spec comment promises ("charged only what is left under it"). `used` is then increased by that oversized fee. Each bug below was found by `allium-explore spec.allium --scope thorough`, which reports a shortest counterexample for each.

## 1. `fees-within-cap` is broken
Setup: account a1 with cap 1, domestic-fee 1, in currency c1. Payments p1 and p2 are both in c1 with cost 1.
1. `quote(p1)`: room is 1, which covers the fee of 1. fee(p1)=1 and used=1.
2. `quote(p2)`: room is 0, which is less than 1, so fee(p2) := cap = 1 where it should be 0. used=2.
3. `settle(p2)` sends `charged(p2, a1, 1)`.
4. `settle(p1)` sends `charged(p1, a1, 1)`.

The fees paid by a1 total 2, which exceeds its cap of 1.

## 2. `domestic-pays-at-most-domestic-fee` is broken
Setup: a1 with cap 3, domestic-fee 2, in currency c1. p1 and p2 are both in c1 with cost 1.
1. `quote(p1)`: fee 2 and used=2.
2. `quote(p2)`: room is 1, which is less than 2, so fee := cap = 3. The fee stays below the cap only by luck.
3. `settle(p2)` sends `charged(p2, a1, 3)`.

A domestic payment is charged 3, which is more than the domestic fee of 2.

## 3. `foreign-pays-at-most-foreign-fee` is broken
Setup: a1 in c1 with cap 2, domestic-fee 2, foreign-fee 1. p1 is in c1 and p2 is in c2. Both have cost 1.
1. `quote(p1)`: domestic fee 2 and used=2.
2. `quote(p2)`: this is foreign, and room is 0, which is less than 1. fee := cap = 2.
3. `settle(p2)` sends `charged(p2, a1, 2)`.

A foreign payment is charged 2, which is more than the foreign fee of 1. It should be charged 0.

## Not broken within the scope
`one-fee-per-payment` and `debit-is-cost-and-fee` have no counterexample within the checked scope (up to 2 payments, 1 account, numbers up to 3, 12 steps). They are not proved for every size.
