# Findings

## Bug: fee type is chosen by comparing the payment currency to the global `home`, not to the paying account's currency

Guarantees broken: `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`. The same claims fail in `production`.

The spec says a payment is domestic if it is in the account's own currency (`ccy(from(p))`). `Pricing.quote` tests `currency(p) != home` instead. `home` is a single global currency that is unrelated to any account.

Run 1 (breaks the domestic guarantee). Givens: currencies c1 and c2, `home = c2`, account a1 with `ccy = c1`, `cap = 3`, `domestic-fee = 1`, `foreign-fee = 2`, and payment p1 from a1 with `currency = c1` and `cost = 1`.
1. `quote(p1)`: `currency(p1)` is c1, which differs from `home`, so the foreign branch runs. The fee is 2.
2. `settle(p1)` sends `charged(p1, a1, 2)`.
3. The payment is in the account's own currency (c1 = ccy(a1)), so the fee must be at most `domestic-fee` = 1. It is 2.

Run 2 (breaks the foreign guarantee). Use the same givens with `home = c1`, `ccy(a1) = c2`, `domestic-fee = 2` and `foreign-fee = 1`, and p1 in c1.
1. `quote(p1)`: `currency(p1)` equals `home`, so the domestic branch runs. The fee is 2.
2. `settle(p1)` sends `charged(p1, a1, 2)`.
3. The payment is in a currency other than `ccy(a1)`, so the fee must be at most `foreign-fee` = 1. It is 2.

Evidence: `allium-explore spec.allium --size 2 --numbers 3 --steps 8` reports all four of these claims failing in 2 steps (quote, then settle). The default scope of 1 of each type finds nothing, because a counterexample needs two currencies.

Fix: replace `currency(p) != home` with `currency(p) != ccy(from(p))`.

The other claims (`one-fee-per-payment`, `fees-within-cap`, `debit-is-cost-and-fee`) found no violation within the scope I checked. I did not prove them for every size.
