# Findings

## 1. `fees-within-cap` broken: fee is clamped to `cap`, not to the remaining headroom

Guarantee broken: `Charging.fees-within-cap` (`fees-paid(fees, a) <= cap(a)`). The prose says that once the cap is reached, further payments are charged only what is left under it.

In `Pricing.quote`, the `false` branches (`spec.allium:76` and `:81`) run when `cap - used < fee`. They set `fee(p) := cap(from(p))`. The remainder is `cap - used`, so they should set `fee(p) := cap(from(p)) - used(from(p))`. `used` is then increased by `fee(p)`, so the account's total can exceed the cap.

Steps to reproduce:
1. Account A has `cap = 5`, `domestic-fee = 3`, and `ccy = home`.
2. Payments P1 and P2 are both from A, in A's currency, with cost > 0.
3. Quote P1. Here `used = 0`, `cap - used = 5 >= 3`, so `fee(P1) = 3` and `used = 3`.
4. Quote P2. Here `cap >= used` holds (5 >= 3), but `cap - used = 2 < 3`. The `false` branch sets `fee(P2) = cap = 5`, and `used = 8`.
5. Settle P1 and P2. The fees sent are 3 and 5, so `fees-paid(A) = 8 > cap(A) = 5`.

The foreign-currency path fails the same way.

The same bug shows up even when the cap is already exactly used up. Take `used = cap` and `cap > 0`. The guard `cap >= used` still passes, the remainder is 0, and the fee charged is a full `cap`. A fee of 0 should be charged.

Fix: in both `false` branches, use `fee(p) := cap(from(p)) - used(from(p))`.
