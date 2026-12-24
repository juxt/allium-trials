# Findings

## Root cause (one bug, three broken guarantees)

In `Pricing.quote`, when the room left under the cap is smaller than the normal fee, the fee is set to `cap(from(p))`. The remaining room is `cap(from(p)) - used(from(p))`, so the fee should be that. Once `used > 0`, the quoted fee is too large. It exceeds the room left, and it can also exceed the domestic or foreign fee. `used` then grows by that oversized fee.

The checker (`allium-explore spec.allium --size 2 --numbers 3 --steps 8`) confirmed all three counterexamples below. Each has the shortest length it reports.

### 1. `fees-within-cap` is broken (4 steps)
Setup: account a1 with cap 1, domestic-fee 1, foreign-fee 1. Payments p1 and p2 are both from a1, in a1's own currency, each with cost 1.
1. `quote(p1)`: room is 1 and the fee is 1, so fee(p1) = 1 and used = 1.
2. `quote(p2)`: room is 0, which is less than 1, so fee(p2) = cap = 1. This should have been 0. used becomes 2.
3. `settle(p2)` sends a fee of 1.
4. `settle(p1)` sends a fee of 1.

The fees paid by a1 total 2, which is above its cap of 1.

### 2. `domestic-pays-at-most-domestic-fee` is broken (3 steps)
Setup: a1 with cap 3, domestic-fee 2, foreign-fee 1. Payments p1 and p2 are both domestic, with cost 1.
1. `quote(p1)`: fee 2, used 2.
2. `quote(p2)`: room is 1, which is less than 2, so fee = cap = 3. used becomes 5.
3. `settle(p2)` sends `charged(p2, a1, 3)`.

The domestic fee is 2, but the charge is 3.

### 3. `foreign-pays-at-most-foreign-fee` is broken (3 steps)
Setup: currencies c1 and c2. a1 has ccy c1, cap 2, domestic-fee 2, foreign-fee 1. p1 is in c1 and p2 is in c2, both with cost 1.
1. `quote(p1)`: domestic fee 2, used 2.
2. `quote(p2)`: the payment is foreign and the room is 0, which is less than 1, so fee = cap = 2. used becomes 4.
3. `settle(p2)` sends `charged(p2, a1, 2)`.

The foreign fee is 1, but the charge is 2. The cap is exhausted, so the correct fee is 0.

## Fix
Use `cap(from(p)) - used(from(p))` in the two `false ->` arms of `quote`.

## Not found
`one-fee-per-payment` and `debit-is-cost-and-fee` showed no violation within the scope searched (2 of each type, numbers up to 3, 8 steps). I did not prove them for every size.
