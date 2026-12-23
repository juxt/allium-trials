# Findings

## Bug 1: Domestic vs foreign is decided against `home`, not the paying account's currency

**Guarantees broken:** `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`.

The header comment and both guarantees define a payment as domestic when `currency(p) == ccy(from(p))`. `Pricing.quote` instead tests `currency(p) != home` (spec.allium:72). `home` is a global currency and has no connection to the account's own currency.

**Trace 1 (domestic payment charged the foreign fee):**
1. Let `home = H` and let an account `A` have `ccy(A) = X`, where `X != H`. Set `cap(A) = 10`, `domestic-fee(A) = 1` and `foreign-fee(A) = 5`.
2. Payment `p` is from `A` with `currency(p) = X` and `cost(p) > 0`. It is in the account's own currency, so it is domestic.
3. `quote(p)` sees `currency(p) != home`, takes the foreign branch, and sets `fee(p) = 5`.
4. `settle(p)` sends `charged(p, A, 5)`.
5. The guarantee requires `f.m <= domestic-fee(A) = 1`, but `f.m = 5`. This breaks `domestic-pays-at-most-domestic-fee`.

**Trace 2 (foreign payment charged the domestic fee):**
1. Let `ccy(A) = X` with `X != H`, `domestic-fee(A) = 5` and `foreign-fee(A) = 1`. Set `cap(A)` to at least 5.
2. Payment `p` is from `A` with `currency(p) = H`. It is in another currency, so it is foreign.
3. `quote(p)` sees `currency(p) == home`, takes the domestic branch, and sets `fee(p) = 5`.
4. The charged fee of 5 exceeds `foreign-fee(A) = 1`. This breaks `foreign-pays-at-most-foreign-fee`.

**Fix:** replace the test with `currency(p) != ccy(from(p))`.
