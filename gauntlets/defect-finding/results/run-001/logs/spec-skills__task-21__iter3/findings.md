# Findings

## Bug: domestic/foreign classification uses the global `home` currency, not the account's currency

**Guarantees broken:** `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`
(also as `production.*`). The header says a payment is domestic when it is in the *account's own currency*
(`currency(p) == ccy(from(p))`). `Pricing.quote` instead tests `currency(p) != home`, which ignores `ccy(from(p))`.

**Counterexample** (found by `allium-explore spec.allium --scope thorough`, 2 steps; the default scope is too
small to show it):
- World: currencies c1, c2; `home = c1`; account a1 (ccy c2, cap 2, domestic-fee 1, foreign-fee 2);
  payment p1 (from a1, currency c2, cost 1).
- Step 1: `quote(p1)`. `currency(p1) = c2 != home`, so the foreign branch runs and `fee(p1) := 2`.
- Step 2: `settle(p1)`. It sends `charged(p1, a1, 2)`.
- p1 is in a1's own currency, so it is a domestic payment, and the fee 2 exceeds `domestic-fee(a1) = 1`.
  `domestic-pays-at-most-domestic-fee` is violated.

The foreign guarantee fails by the mirror case. A payment in a currency other than `ccy(a)` that equals `home`
takes the domestic branch. It is charged `domestic-fee`, and that exceeds `foreign-fee` when
`domestic-fee > foreign-fee`.

**Fix:** use `currency(p) != ccy(from(p))` in `quote`.

## Not reported
The other claims (`one-fee-per-payment`, `fees-within-cap`, `debit-is-cost-and-fee`) had no violation in the
scopes I ran. They were not proved. Those scopes were the default, `thorough`, and `--size 2 --numbers 3 --steps 8`.
