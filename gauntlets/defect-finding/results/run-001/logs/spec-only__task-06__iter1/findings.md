# Findings

## Bug: the capped fee is set to the whole cap, not to what is left under it

Location: `Pricing.quote`, the `false ->` branches at lines 76 and 81 (`fee(p) := cap(from(p))`).

Guarantees broken: `fees-within-cap` (and also `domestic-pays-at-most-domestic-fee` / `foreign-pays-at-most-foreign-fee`).

The spec says that once the cap is reached, further payments are charged only what is left under it. That amount is `cap - used`. When the remaining headroom is smaller than the normal fee, `quote` sets the fee to `cap(from(p))`. It ignores `used`.

### Run 1: `fees-within-cap` fails
1. Account A has `ccy = home`, `cap = 5` and `domestic-fee = 3`.
2. Payment p1 is in `home` currency, from A, with cost 1.
   - `quote(p1)`: `used = 0`, remaining is 5 ≥ 3, so `fee = 3` and `used = 3`.
   - `settle(p1)` sends `charged(p1, A, 3)`.
3. Payment p2 is in `home` currency, from A, with cost 1.
   - `quote(p2)`: remaining is 2 < 3, so `fee(p2) := cap = 5` and `used = 8`.
   - `settle(p2)` sends `charged(p2, A, 5)`.
4. `fees-paid(fees, A) = 3 + 5 = 8 > cap(A) = 5`.

### Run 2: the per-payment fee limits fail
The charged fee in step 3 is 5, but `domestic-fee(A)` is 3. That breaks `domestic-pays-at-most-domestic-fee`. A foreign-currency payment shows the same problem against `foreign-fee`.

### Run 3: an account at its cap is charged a full cap again
1. Account A has `cap = 5` and `domestic-fee = 3`, and `used = 5`.
2. Payment p is in `home` currency, from A, and the guard `cap >= used` holds.
3. The remaining headroom is 0, so `fee(p) := 5`. The correct fee is 0.

### Fix
Use `cap(from(p)) - used(from(p))` in both `false` branches.
