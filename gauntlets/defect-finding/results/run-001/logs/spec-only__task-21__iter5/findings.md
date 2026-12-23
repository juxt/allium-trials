# Findings

## Bug 1: Domestic vs. foreign is decided against `home`, not the account's currency

**Guarantees broken:** `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`.

The `Charging` contract defines a payment as domestic when `currency(p) == ccy(from(p))`. `Pricing.quote` instead tests `currency(p) != home` (spec.allium:72). The global `home` currency is unrelated to the paying account's own currency.

**Trace A (domestic payment charged the foreign fee):**
1. Take currencies `home = H` and `X` (X ≠ H). Account `a` has `ccy(a) = X`, `cap(a) = 3`, `domestic-fee(a) = 1` and `foreign-fee(a) = 2`.
2. Payment `p` has `from(p) = a`, `currency(p) = X` and a positive cost.
3. `quote(p)` runs. Since `currency(p) != home`, it takes the foreign branch. Cap minus used is 3, which is at least 2, so `fee(p) := 2`.
4. `settle(p)` sends `charged(p, a, 2)`.
5. The payment is in the account's own currency, so it is domestic. The fee 2 exceeds `domestic-fee(a) = 1`, which violates `domestic-pays-at-most-domestic-fee`.

**Trace B (foreign payment charged the domestic fee):**
1. Use the same currencies, but account `a` has `ccy(a) = X`, `domestic-fee(a) = 2` and `foreign-fee(a) = 1`. The cap is large enough.
2. Payment `p` has `currency(p) = H = home`. This differs from `ccy(a)`, so the payment is foreign.
3. `quote` sees `currency(p) != home` is false and takes the domestic branch, so `fee(p) := 2`.
4. The fee 2 exceeds `foreign-fee(a) = 1`, which violates `foreign-pays-at-most-foreign-fee`.

**Fix:** Replace `currency(p) != home` with `currency(p) != ccy(from(p))`.
