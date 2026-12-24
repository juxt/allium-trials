# Findings

## Bug 1: `quote` decides domestic or foreign by comparing with `home`, not with the paying account's currency

**Where:** `Pricing.quote`, spec.allium:72, `match currency(p) != home`.

**Guarantees broken:** `domestic-pays-at-most-domestic-fee` and `foreign-pays-at-most-foreign-fee`. The header comment says a payment is domestic when it is in the account's own currency. The guarantees test `currency(f.p) == ccy(f.a)`. `quote` never looks at `ccy(from(p))`.

**Run A (domestic payment charged the foreign fee):**
1. Let `home = GBP`. Account `A` has `ccy(A) = EUR`, `domestic-fee(A) = 1`, `foreign-fee(A) = 3`, `cap(A) = 10`.
2. Payment `p` has `from(p) = A`, `currency(p) = EUR` and a positive cost.
3. `quote(p)` runs. `currency(p) != home` is true, so `fee(p) := 3`.
4. `settle(p)` sends `charged(p, A, 3)`.
5. `currency(p) == ccy(A)`, so the fee must be at most `domestic-fee(A) = 1`. It is 3, so the guarantee fails.

**Run B (foreign payment charged the domestic fee):**
1. Let `home = GBP`. Account `A` has `ccy(A) = EUR`, `domestic-fee(A) = 3`, `foreign-fee(A) = 1`, `cap(A) = 10`.
2. Payment `p` is in GBP.
3. `currency(p) != home` is false, so `quote` charges `domestic-fee = 3`.
4. `currency(p) != ccy(A)`, so the fee must be at most `foreign-fee(A) = 1`. It is 3, so the guarantee fails.

Both runs need only an account whose currency differs from `home`. The fix is to compare `currency(p)` with `ccy(from(p))`.
