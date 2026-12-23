# Findings

## Bug: `fees-within-cap` can be broken (checker: fails in 4 steps)

**Guarantee broken:** `fees-within-cap` — total fees charged to an account never exceed `cap(a)`.

**Cause:** `quote` computes a payment's fee from `used(from(p))`, but `used` is only updated in `settle`. Several payments from the same account can therefore be quoted against the same unconsumed headroom before any of them settles.

**Sequence:**
1. Account a1 has cap 1, domestic-fee 1. Payments p1 and p2 are both from a1, in a1's currency.
2. `quote(p1)`: used = 0, so headroom is 1 and fee(p1) = 1.
3. `quote(p2)`: used is still 0, so fee(p2) = 1.
4. `settle(p1)` sends a fee of 1 and sets used = 1.
5. `settle(p2)` sends a fee of 1 (its stale quote). Total fees = 2, which exceeds cap 1.

`settle` also doesn't re-check or clamp the fee against the current `used`.

**Fix:** compute or clamp the fee at settle time, or update `used` at quote time.

No other claim was violated within the scope searched (size 2, numbers 2, 8 steps).
