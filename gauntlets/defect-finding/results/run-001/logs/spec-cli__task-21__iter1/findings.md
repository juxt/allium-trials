# Findings

## Bug: fee class is chosen by `home`, not by the account's currency

`Pricing.quote` decides domestic or foreign with `currency(p) != home`. The spec says a payment is domestic when it is in the currency of the account it is paid from, i.e. `currency(p) == ccy(from(p))`. The contract's guarantees use `ccy(f.a)`. `home` is a global that is unrelated to the account's currency.

Guarantees broken: `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`. Both also fail on `production`. The checker finds each in 2 steps (`allium-explore spec.allium --size 2 --numbers 3 --steps 8`).

### Run 1: breaks `domestic-pays-at-most-domestic-fee`
1. Instance: currencies c1 and c2, with home = c1. Account a1 has ccy c2, cap 2, domestic-fee 1 and foreign-fee 2. Payment p1 is from a1, in currency c2, with cost 1.
2. `quote(p1)`: `currency(p1)` is c2, which is not `home`, so the foreign branch runs and fee(p1) = 2. This payment is in a1's own currency, so it is domestic.
3. `settle(p1)` sends `charged(p1, a1, 2)`. The guarantee requires the fee to be at most `domestic-fee(a1)`, which is 1. It is 2, so the guarantee fails.

### Run 2: breaks `foreign-pays-at-most-foreign-fee`
1. Instance: same currencies, with home = c1. Account a1 has ccy c2, cap 2, domestic-fee 2 and foreign-fee 1. Payment p1 is in currency c1 (which is `home`) and has cost 1.
2. `quote(p1)`: `currency(p1)` equals `home`, so the domestic branch runs and fee(p1) = 2. The payment is in a different currency from a1's, so it is foreign.
3. `settle(p1)` sends `charged(p1, a1, 2)`. The guarantee requires at most `foreign-fee(a1)`, which is 1. It is 2, so the guarantee fails.

Fix: replace `currency(p) != home` with `currency(p) != ccy(from(p))`.

## Checked, no violation found
`one-fee-per-payment`, `fees-within-cap` and `debit-is-cost-and-fee` showed no violation within the scope I ran (2 currencies, 2 accounts, 2 payments, numbers up to 3, 8 steps). They are not proved for every size.
