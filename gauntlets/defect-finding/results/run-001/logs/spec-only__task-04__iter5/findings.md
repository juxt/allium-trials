# Findings

## 1. Fee cap can be exceeded because quotes don't reserve cap (breaks `fees-within-cap`)

`quote` computes `fee(p)` from `used(from(p))`. `used` only increases in `settle`. Quoting and settling are separate actions, so several payments from one account can be quoted against the same `used` value before any of them settles.

Steps:
1. Account A has `cap = 3`, `foreign-fee = 2`, and `used(A) = 0`. Payments p1 and p2 are both from A, in a currency other than `ccy(A)`, and have a positive cost.
2. `quote(p1)`: `cap - used = 3 >= 2`, so `fee(p1) = 2`, and `stage(p1)` becomes `quoted`.
3. `quote(p2)`: `used` is still 0, so `fee(p2) = 2`, and `stage(p2)` becomes `quoted`.
4. `settle(p1)` sends a fee of 2 and sets `used(A) = 2`.
5. `settle(p2)` sends a fee of 2 and sets `used(A) = 4`.

The fee history for A now totals 4, which is more than `cap(A) = 3`. This violates `fees-within-cap`. The spec promises that further payments are charged only what is left under the cap.

The same thing happens with domestic fees. The per-payment guarantees (`one-fee-per-payment`, the domestic and foreign maxima) still hold. Only the cap guarantee breaks.

Fix: make `used` increase at quote time, or recompute the fee in `settle` from the current `used`.
