# Findings

Root cause: `Pricing.quote` decides domestic vs foreign with `currency(p) != home`, the global `home` currency. The guarantees and the header comment use the currency of the account paid from (`ccy(from(p))`). The two agree only for accounts whose `ccy` is `home`.

## 1. `domestic-pays-at-most-domestic-fee` is broken
Setup: `home = c1`. Account a1 has `ccy = c2`, `domestic-fee = 1`, `foreign-fee = 5`, and a large cap. Payment p1 is from a1, in currency c2 (a1's own currency), with cost 1.
1. `quote(p1)`: `c2 != home` is true, so the foreign fee 5 is charged. `used` becomes 5.
2. `settle(p1)`: sends `charged(p1, a1, 5)`.
3. The payment is domestic for a1, because `currency(p1) == ccy(a1)`. The guarantee requires `5 <= domestic-fee(a1) = 1`, so it fails.

## 2. `foreign-pays-at-most-foreign-fee` is broken
Setup: the same account a1 (`ccy = c2`), with `domestic-fee = 5`, `foreign-fee = 1` and a large cap. Payment p1 is from a1, in currency `home = c1`, which is foreign for a1.
1. `quote(p1)`: `c1 != home` is false, so the domestic fee 5 is charged.
2. `settle(p1)`: sends `charged(p1, a1, 5)`.
3. The guarantee requires `5 <= foreign-fee(a1) = 1`, so it fails.

`allium-explore` confirms both as 2-step counterexamples (quote, then settle) for `Charging` and for `production`.

Fix: use `currency(p) != ccy(from(p))` in `quote`.

The checker found no violation of the other three guarantees (`one-fee-per-payment`, `fees-within-cap`, `debit-is-cost-and-fee`) within scope 2 of each type, numbers up to 3 and 8 steps. They are not proved for every size.
