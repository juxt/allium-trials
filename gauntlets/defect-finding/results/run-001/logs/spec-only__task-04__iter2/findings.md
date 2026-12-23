# Findings

## 1. `fees-within-cap` broken: fee is fixed at quote time, but `used` only changes at settle time

**Guarantee broken:** `Charging.fees-within-cap`: for every account, `fees-paid(fees, a) <= cap(a)`.

**Cause:** `quote` computes `fee(p)` from `used(from(p))` and stores it. `used` is only increased in `settle`. Several payments from the same account can therefore be quoted while `used` is still unchanged. Each one gets a fee calculated against the same remaining headroom. `settle` does not recompute or clamp the fee.

**Trace:**
1. Account `a` has `cap = 5`, `domestic-fee = 3`, and `used(a) = 0`. Payments `p1` and `p2` both come from `a` and are in `ccy(a)`, with positive costs.
2. `quote(p1)`: `stage = new` and `cap >= used`. The remaining headroom is 5, which is at least 3, so `fee(p1) = 3`.
3. `quote(p2)`: `used(a)` is still 0, so `fee(p2) = 3`.
4. `settle(p1)`: sends `charged(p1, a, 3)` and sets `used(a) = 3`.
5. `settle(p2)`: sends `charged(p2, a, 3)` and sets `used(a) = 6`.

`fees-paid(fees, a) = 6 > cap(a) = 5`, so the guarantee fails. The same happens with foreign-currency payments and `foreign-fee`.

**Fix direction:** compute the fee in `settle` from the current `used`. Alternatively, have `settle` clamp the fee to `cap - used`. The debit must use the clamped fee.
