# Findings

## Bug: domestic/foreign is decided against the global `home` currency, not the account's currency

**Guarantees broken:** `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee` (also the `production.*` copies). The checker reports both failing in 2 steps with 2 Currencies, 2 Payments, 1 Account and numbers up to 3.

**Cause:** `Pricing.quote` chooses the tariff with `currency(p) != home`. The guarantees, and the header comment, define "domestic" as `currency(p) == ccy(from(p))`. Nothing ties `ccy(a)` to `home`, so the two tests disagree whenever an account's currency is not `home`.

**Run (the checker's counterexample is 2 steps, the same shape):**
1. Take currencies c1 and c2, with `home = c1`. Take an account a1 with `ccy = c2`, `cap = 3`, `domestic-fee = 1` and `foreign-fee = 3`. Take a payment p1 from a1 with `currency = c2` (the account's own currency, so domestic) and `cost = 1`.
2. `quote(p1)`: `currency(p1) != home` is true, so the foreign branch runs and `fee(p1) := 3`. It should be at most the domestic fee, 1.
3. `settle(p1)` sends `charged(p1, a1, 3)`. For this fee, `currency(p) == ccy(a)` holds and `3 <= domestic-fee(a) = 1` is false, so the guarantee is violated.

The mirror case also fails. With `ccy(a1) = c1 = home` and a payment in c2, a foreign payment gets a fee capped by `domestic-fee` instead of `foreign-fee`. If `foreign-fee < domestic-fee`, the foreign guarantee breaks.

**Fix:** use `currency(p) != ccy(from(p))` in `quote`.

The other claims (`one-fee-per-payment`, `fees-within-cap`, `debit-is-cost-and-fee`) found no violation within the scopes I ran. These were bounded searches, not proofs, and I found no counterexample.
