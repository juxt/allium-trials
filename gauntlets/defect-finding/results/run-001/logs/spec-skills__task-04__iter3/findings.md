# Findings

## Bug: `fees-within-cap` is broken (fee quoted against stale `used`)

Guarantee broken: `fees-within-cap` (an account's total fees never exceed `cap(a)`). Confirmed by `allium-explore` (counterexample, 4 steps).

`Pricing.quote` computes `fee(p)` from `used(from(p))` at quote time. `used` only changes later, in `settle`. Several payments from one account can therefore be quoted before any of them settles, and each is quoted against the same `used`.

Steps (one account a with cap 1, domestic-fee 1; payments p1, p2 from a in a's currency):
1. `quote(p1)`: used(a)=0, so fee(p1)=1.
2. `quote(p2)`: used(a) is still 0, so fee(p2)=1.
3. `settle(p1)`: sends fee 1 and sets used(a)=1.
4. `settle(p2)`: sends fee 1 and sets used(a)=2.

Total fees charged to a are 2, which is more than cap 1.

Fix: compute the fee in `settle` from the current `used`, or reserve the fee in `used` at quote time.

No other bug found. The other four guarantees showed no violation within the scope searched (2 payments, numbers up to 3, 8 steps). That is not a proof.
