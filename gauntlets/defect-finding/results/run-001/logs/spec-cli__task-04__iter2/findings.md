# Findings

## Bug 1: `fees-within-cap` broken by quoting before settling

**Guarantee:** `fees-within-cap` — the fees an account pays never exceed `cap(a)`.

**Cause:** `quote` computes a payment's fee from `used(from(p))`. `used` only increases in `settle`. Several payments on one account can therefore be quoted against the same unspent headroom, and each is quoted the full fee. Settling them all then pushes the total over the cap.

**Run** (the checker finds it in 4 steps, with 2 payments):
1. Take an account `a` with `cap(a) = 1` and `domestic-fee(a) = 1`, and two payments `p1` and `p2` from `a` in the account's currency.
2. `quote(p1)`: `used = 0`, headroom is 1, so `fee(p1) = 1`.
3. `quote(p2)`: `used` is still 0, so `fee(p2) = 1`.
4. `settle(p1)` sends `charged(p1, a, 1)` and sets `used = 1`.
5. `settle(p2)` sends `charged(p2, a, 1)`. The total fees paid come to 2, which is more than `cap(a) = 1`.

**Fix:** Reserve the fee at quote time by also adding it to `used` then. Alternatively, compute the fee at `settle` time from the current `used`.

No other claims were violated within the default scope (2 payments, 8 steps).
