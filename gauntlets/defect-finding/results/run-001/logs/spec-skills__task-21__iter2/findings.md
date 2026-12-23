# Findings

Checker: `allium-explore spec.allium --scope thorough --steps 8` (also `--size 2 --numbers 3 --steps 8`).
Both runs print "fails (2 steps)" for `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`
(and their `production.` copies). The default derived scope (1 Currency) prints "no violation within" because it cannot
tell the two currencies apart.

## Bug: domestic/foreign is decided against `home`, not the paying account's currency

Guarantees broken: `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`.
The header says a payment in the account's own currency pays the domestic fee, and any other currency pays the foreign fee.
`Pricing.quote` instead tests `currency(p) != home` (spec.allium:72), a single global currency, and never looks at `ccy(from(p))`.

Run (2 steps):
1. Setup: currencies c1 and c2, `home = c1`. Account a1 has `ccy = c2`, a large cap, `domestic-fee = 1` and `foreign-fee = 5`.
   Payment p1 is from a1 with `currency = c2`, which is a1's own currency, so it should be domestic.
2. `quote(p1)`: `currency(p1) != home` is true (c2 != c1), so the fee is set to `foreign-fee` = 5.
3. `settle(p1)` sends `charged(p1, a1, 5)`.

Result: `currency(p1) == ccy(a1)` but `5 > domestic-fee(a1) = 1`, so `domestic-pays-at-most-domestic-fee` is broken.

The mirror run breaks `foreign-pays-at-most-foreign-fee`. Take an account with `ccy = c1 = home`, `domestic-fee = 5` and
`foreign-fee = 1`, and a payment in c2. `quote` sees c2 != home and charges 1, which is fine. Now take a payment in c1 from
an account with `ccy = c2`, `foreign-fee = 1` and `domestic-fee = 5`. `quote` sees c1 == home and charges the domestic fee of 5.
The payment's currency differs from the account's, so the foreign cap of 1 is exceeded.

Fix: replace `currency(p) != home` with `currency(p) != ccy(from(p))`. `home` is then unused.

## Not found

The checker prints "no violation within" for `one-fee-per-payment`, `fees-within-cap` and `debit-is-cost-and-fee`.
None of the three is proved for every size, and the search covered only small scopes. I found no breaking run for them
by reading the spec. I report no bug for them.
