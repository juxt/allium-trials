# Findings

All from `allium-explore spec.allium --scope thorough --numbers 3` (the default scope finds nothing because it has one payment). The `production.*` copies of each claim fail the same way.

## Bug: the partial fee is computed from the cap, not from what is left under it

`Pricing.quote`, in the branches where the remaining allowance is below the fee (`false ->`), sets `fee(p) := cap(from(p))`. The spec says the payment is charged "only what is left under" the cap, so the fee should be `cap(from(p)) - used(from(p))`. When an earlier payment has already used part of the cap, the fee is too high. `used` is then raised by the inflated fee, so it passes the cap too.

Guarantees broken:

1. `fees-within-cap`: fails (4 steps).
   - Account a1 has cap 1 and domestic-fee 1. Payments p1 and p2 are both from a1, in a1's currency, with cost 1.
   - `quote(p1)` charges fee 1 and sets used to 1.
   - `quote(p2)` finds no allowance left and sets fee := cap = 1, so used becomes 2.
   - `settle(p2)` and `settle(p1)` each send a fee of 1, so a1 pays 2, which is over the cap of 1.
2. `domestic-pays-at-most-domestic-fee`: fails (3 steps).
   - a1 has cap 3, domestic-fee 2, foreign-fee 1. p1 and p2 are domestic with cost 1.
   - `quote(p1)` sets fee 2 and used 2.
   - `quote(p2)` has only 1 left, so it sets fee := cap = 3, which is more than the domestic fee of 2.
   - `settle(p2)` sends `charged(p2, a1, 3)`.
3. `foreign-pays-at-most-foreign-fee`: fails (3 steps).
   - Two currencies c1 and c2. a1 has ccy c1, cap 2, domestic-fee 2, foreign-fee 1.
   - p1 is in c1 and p2 is in c2, both with cost 1.
   - `quote(p1)` sets fee 2 and used 2.
   - `quote(p2)` is foreign with 0 left, so it sets fee := cap = 2, which is more than the foreign fee of 1.
   - `settle(p2)` sends `charged(p2, a1, 2)`.

## Not found
- `one-fee-per-payment` and `debit-is-cost-and-fee`: "no violation within" the thorough scope (2 currencies, 1 account, 2 payments, numbers up to 3, 12 steps). This is a search result only, not a proof.
- The two queue prefix claims are "proved, assuming" and "vacuous: never triggered", so they say nothing about runs.
