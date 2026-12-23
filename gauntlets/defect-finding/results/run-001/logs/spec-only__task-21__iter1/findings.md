# Findings

## 1. `quote` decides domestic vs foreign by comparing with `home`, not with the account's currency

**Location:** `Pricing.quote`, which tests `currency(p) != home`.

**Guarantees broken:** `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`. The header comment defines a domestic payment as one in the paid-from account's own currency, `ccy(from(p))`. `home` is a single global currency and is unrelated to any particular account.

**Run 1 (domestic payment charged the foreign fee):**
1. Let `home = GBP`. Account A has `ccy(A) = EUR`, `domestic-fee(A) = 1`, `foreign-fee(A) = 5` and `cap(A) = 10`.
2. Payment p is from A, with `currency(p) = EUR` and `cost(p) > 0`. It is in A's own currency, so it is domestic.
3. `quote(p)` runs. `currency(p) != home` is true, so the foreign branch applies and `fee(p) = 5`.
4. `settle(p)` sends `charged(p, A, 5)`.
5. For this event `currency(p) == ccy(A)` holds but `5 <= domestic-fee(A) = 1` does not. The guarantee fails.

**Run 2 (foreign payment charged the domestic fee):**
1. Use the same setup, but swap the fees so that `foreign-fee(A) = 1` and `domestic-fee(A) = 5`.
2. Payment p is from A with `currency(p) = GBP`, which equals `home`. It differs from `ccy(A) = EUR`, so it is foreign.
3. `quote(p)` takes the `false` branch (`currency(p) != home` is false) and sets `fee(p) = 5`, the domestic fee.
4. `settle(p)` sends `charged(p, A, 5)`.
5. For this event `currency(p) != ccy(A)` holds but `5 <= foreign-fee(A) = 1` does not. The guarantee fails.

**Fix:** use `currency(p) != ccy(from(p))` in place of `currency(p) != home`.
