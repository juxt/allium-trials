# Findings

Checked with `allium-explore spec.allium --size 2 --numbers 3 --steps 8`. At the default scope (1 of each type, numbers up to 1) every claim read "no violation within", so the bug only shows at the wider scope.

## Bug: `quote` decides "domestic" by comparing to the global `home` currency, not the paying account's currency

Guarantees broken: `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`. The checker reports both as `fails (2 steps)`, for `Charging` and for `production`.

The spec's intent is that a payment is domestic when `currency(p) == ccy(from(p))`. `Pricing.quote` instead tests `currency(p) != home`. `home` is a single global currency that is unrelated to the account's currency.

Run 1, which breaks the domestic guarantee:
1. Take currencies c1 and c2 with `home = c1`. Take account a1 with `ccy = c2`, `domestic-fee = 1`, `foreign-fee = 3` and `cap = 3`.
2. Take payment p1 from a1 with `currency = c2` and `cost >= 1`. This payment is in the account's own currency, so it is domestic.
3. `quote(p1)`: `currency(p1) != home` is true, so the foreign branch runs and `fee(p1) = 3`.
4. `settle(p1)` sends `charged(p1, a1, 3)`. The payment is domestic and `3 > domestic-fee = 1`, so the guarantee fails.

Run 2, which breaks the foreign guarantee, is the mirror image:
1. Take an account with `ccy = c2`, `foreign-fee = 1` and `domestic-fee = 3`, and `home = c1`.
2. Take a payment with `currency = c1`. It is foreign for the account, but equals `home`.
3. `quote` takes the domestic branch and charges 3, which is more than the foreign fee of 1.

Fix: use `currency(p) != ccy(from(p))` in `quote`.

## Not found

The checker found no violation of `one-fee-per-payment`, `fees-within-cap` or `debit-is-cost-and-fee`. Within the scope above (up to 2 Currency, 2 Account, 2 Payment; numbers up to 3; runs up to 8 steps) the search exhausted the reachable states. None of these three has a proof (each reads "no violation within"), and the two queue claims are vacuous.
