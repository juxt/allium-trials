# Findings

## Bug: domestic/foreign is decided against the global `home` currency, not the paying account's currency

**Guarantees broken:** `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`.
`allium-explore --size 2 --numbers 2 --steps 8` reports both failing, with a 2-step counterexample, in `Bank` and in `production`.

**Cause:** `Pricing.quote` picks the fee tier with `currency(p) != home`. The guarantees and the header comment define "domestic" as `currency(p) == ccy(from(p))`. `home` is a single global currency and is unrelated to the account's own currency, so the two tests disagree whenever `ccy(from(p)) != home`.

**Run 1 (domestic payment charged the foreign fee):**
1. Let `home = c1`. Account `a1` has `ccy = c2`, `domestic-fee = 1`, `foreign-fee = 5`, `cap = 10`.
2. Payment `p1` has `from = a1`, `currency = c2` (the account's own currency, so it is domestic) and `cost = 1`.
3. `quote(p1)`: `currency(p1) != home`, so the foreign branch runs and `fee(p1) = 5`.
4. `settle(p1)` sends `charged(p1, a1, 5)`. This is a domestic payment with `5 > domestic-fee = 1`, so `domestic-pays-at-most-domestic-fee` is violated.

**Run 2 (foreign payment charged the domestic fee):**
1. Same setup, but `p1` has `currency = c1 = home`, which is foreign to `a1`.
2. `quote` takes the domestic branch and charges 1, which is less than `foreign-fee`. Here `foreign-pays-at-most-foreign-fee` holds in this run, but the fee tiers are still swapped. Whenever `domestic-fee > foreign-fee`, the swapped tier breaks the foreign guarantee too.

**Fix:** In `quote`, test `currency(p) != ccy(from(p))` instead of `currency(p) != home`.

## Not found
`one-fee-per-payment`, `fees-within-cap` and `debit-is-cost-and-fee` show no violation within the scope. They were not proved for every size.
