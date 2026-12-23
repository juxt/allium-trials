# Findings

## Bug: domestic/foreign fee is decided against the global `home` currency, not the account's currency

**Guarantees broken:** `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee` (both in contract `Charging`). The spec's header says a payment is domestic when it is in the *account's own* currency, and the guarantees use `ccy(f.a)`.

**Cause:** `Pricing.quote` picks the fee with `currency(p) != home`. It never compares against `ccy(from(p))`. The two tests differ whenever an account's currency is not `home`.

**Run (found by `allium-explore spec.allium --size Currency=2 --numbers 3 --steps 4`, which reports `fails 2 steps` for both guarantees and their `production.` copies):**
- Currencies c1 and c2. `home = c1`.
- Account a1 has `ccy = c2`, `cap = 2`, `domestic-fee = 1`, `foreign-fee = 2`.
- Payment p1 is from a1, in currency c2 (the account's own currency), with `cost = 1`.
1. `quote(p1)`: c2 != home, so the foreign fee is chosen and `fee(p1) = 2`.
2. `settle(p1)` sends `charged(p1, a1, 2)`. p1 is domestic for a1, but 2 > `domestic-fee(a1)` = 1. This breaks `domestic-pays-at-most-domestic-fee`.

The mirror case breaks `foreign-pays-at-most-foreign-fee`. Take an account in c2 with `domestic-fee` greater than `foreign-fee`, and a payment in `home`. The payment is foreign for the account, but `quote` charges the domestic fee.

**Why it was missed:** the default scope has one Currency, so `ccy(a)` always equals `home`. The failure appears only with 2 or more currencies.

The other guarantees (`one-fee-per-payment`, `fees-within-cap`, `debit-is-cost-and-fee`) showed "no violation within" the scope I ran (2 Currency, 2 Account, 2 Payment, numbers up to 3, 4 steps). That is a bounded search, not a proof.
