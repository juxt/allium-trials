# Findings

## Bug: partial fee when the cap is nearly exhausted charges the whole cap, not the remainder
Breaks: `fees-within-cap` (also `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`).

In `Pricing.quote`, when `cap - used < fee` the fee is set to `cap(from(p))` rather than `cap(from(p)) - used(from(p))`. The spec says further payments are charged only what is left under the cap.

Steps (domestic case; the foreign case is the same):
1. Account a: cap 3, domestic-fee 2. Payments p1 and p2 from a, both in a's currency.
2. quote(p1): remaining 3 >= 2, so fee(p1) = 2 and used = 2.
3. quote(p2): remaining 1 < 2, so fee(p2) = cap = 3 and used = 5.
4. settle(p1) and settle(p2) emit fees 2 and 3. The total is 5, above cap 3 (`fees-within-cap`). The fee of 3 also exceeds domestic-fee 2.

`allium-explore` confirms counterexamples: `fees-within-cap` in 4 steps, and the two per-fee claims in 3 steps.

Fix: use `cap(from(p)) - used(from(p))` in both `false` branches.
