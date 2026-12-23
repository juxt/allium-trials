# Findings

## Bug: domestic/foreign classification uses the global `home` currency, not the account's currency

**Guarantees broken:** `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`. Both define "domestic" as `currency(p) == ccy(from(p))`.

**Cause:** `Pricing.quote` picks the fee schedule with `currency(p) != home`. It never compares against `ccy(from(p))`. The two tests disagree whenever an account's currency is not `home`.

**Counterexample** (2 steps, found by `allium-explore --size 2 --numbers 3 --steps 8`):
- Currencies c1 and c2. `home = c1`.
- Account a1 has `ccy = c2`, `cap = 2`, `domestic-fee = 1`, `foreign-fee = 2`.
- Payment p1 is from a1, with `currency = c2` and `cost = 1`.

Steps:
1. `quote(p1)`: `currency(p1) = c2 != home`, so the foreign branch runs and `fee(p1) = 2`.
2. `settle(p1)`: sends `charged(p1, a1, 2)`.

p1 is in the account's own currency, so it is domestic. It was charged 2, which is more than `domestic-fee(a1) = 1`. This violates `domestic-pays-at-most-domestic-fee`.

The mirror case breaks `foreign-pays-at-most-foreign-fee`. Take an account with `ccy = home` and a payment in another currency, or an account with `ccy != home` and a payment in `home`. The payment is charged under the wrong schedule, so it can exceed the fee for its real class. Both claims fail in the ledger.

**Fix:** compare `currency(p) != ccy(from(p))` in `quote`.

No other claim failed in the scope searched (Currency, Account and Payment each up to 2, numbers up to 3, runs up to 8 steps). That covers `one-fee-per-payment`, `fees-within-cap` and `debit-is-cost-and-fee`. They were not proved for every size.
