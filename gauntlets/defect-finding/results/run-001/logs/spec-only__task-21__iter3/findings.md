# Findings

## Bug 1: Foreign/domestic is decided against `home`, not the paying account's currency

**Guarantees broken:** `foreign-pays-at-most-foreign-fee` and `domestic-pays-at-most-domestic-fee`.

**Where:** `Pricing.quote` (spec.allium:72) tests `currency(p) != home`. The guarantees (lines 49 and 52) and the header comment define domestic and foreign by comparing `currency(p)` with `ccy(from(p))`, the account's own currency.

**Run 1 (foreign guarantee fails):**
1. Let `home = USD`. Account A has `ccy(A) = EUR`, `domestic-fee(A) = 5`, `foreign-fee(A) = 1` and `cap(A) = 10`.
2. Payment p is from A, has `currency(p) = USD` and `cost(p) = 1`.
3. `quote(p)` runs. `currency(p) != home` is false, so the domestic branch is taken. Since `cap - used = 10 >= 5`, `fee(p) := 5`.
4. `settle(p)` sends `charged(p, A, 5)`.
5. The payment is in USD and the account is in EUR, so it is foreign. The guarantee requires `5 <= foreign-fee(A) = 1`, which fails.

**Run 2 (domestic guarantee fails):**
1. Use the same `home = USD`. Account B has `ccy(B) = EUR`, `domestic-fee(B) = 1`, `foreign-fee(B) = 5` and `cap(B) = 10`.
2. Payment q is from B, has `currency(q) = EUR` and `cost(q) = 1`.
3. `quote(q)` runs. `currency(q) != home` is true, so the foreign branch is taken and `fee(q) := 5`.
4. The payment is in the account's own currency, so it is domestic. The guarantee requires `5 <= domestic-fee(B) = 1`, which fails.

**Fix:** use `currency(p) != ccy(from(p))` in `quote`.
