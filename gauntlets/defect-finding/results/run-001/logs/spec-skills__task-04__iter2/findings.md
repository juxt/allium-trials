# Findings

## Bug: `fees-within-cap` broken — fee is fixed at quote time, against a stale `used`

**Guarantee broken:** `Charging.fees-within-cap` (total fees charged to an account never exceed `cap(a)`). `allium-explore` reports it failing in 4 steps, for both `Pricing` and `Bank`.

**Cause:** `quote` computes `fee(p)` from `cap - used(from(p))` and stores it. `used` only grows later, in `settle`. Nothing recomputes the fee when `settle` runs. Two payments from the same account can therefore both be quoted against the same remaining headroom.

**Run:** Account `a` has cap 1 and domestic-fee 1, and both payments are in the account's own currency. Payments `p1` and `p2` are both from `a`, with cost 1 each.
1. `quote(p1)`: used = 0, headroom 1 ≥ 1, so fee(p1) = 1.
2. `quote(p2)`: used is still 0, so fee(p2) = 1.
3. `settle(p1)`: sends a fee of 1 and sets used = 1.
4. `settle(p2)`: sends a fee of 1, so fees-paid(a) = 2 > cap = 1.

The same happens with the foreign fee.

**Fix:** compute the fee in `settle` from the current `used`, or make `quote` and `settle` one step. Alternatively, `settle` could clamp `fee(p)` to `cap - used`.

No other guarantee was found violated. The checker found no violation for the others within its scope, and proved none of them for every size. `debit-is-cost-and-fee` and the per-currency fee limits hold because `settle` debits exactly `cost + fee(p)`.
