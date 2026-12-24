# Findings

## Bug 1: `fees-within-cap` is broken (stale quotes)

**Guarantee broken:** `fees-within-cap`. The fees an account pays must never exceed `cap(a)`. This also breaks the guarantee in the header comment that further payments are charged only what is left under the cap.

**Cause:** `quote` computes a payment's fee from `cap - used` at quote time and stores it in `fee(p)`. `settle` then charges that stored value without checking it against the current `used`. Several payments can be quoted before any is settled. Each of them sees the same `used` and so the same headroom.

**Counterexample.** The checker found this one as its shortest, at 4 steps.
- Setup: one currency `c1`. Account `a1` has `ccy` c1, `cap` 1, `domestic-fee` 1 and `foreign-fee` 1. Payments `p1` and `p2` are both from `a1`, in currency `c1`, with cost 1.
1. `quote(p1)`: `used` is 0, so `fee(p1)` = 1.
2. `quote(p2)`: `used` is still 0, so `fee(p2)` = 1.
3. `settle(p2)`: charges a fee of 1 and sets `used(a1)` = 1.
4. `settle(p1)`: charges a fee of 1 again and sets `used(a1)` = 2.

The fees paid by `a1` total 2, but `cap(a1)` is 1. The same failure shows up in `production.fees-within-cap`.

**Fix:** compute the fee in `settle`, or re-clamp it there to `min(fee, cap - used)`.

## Other claims

I found no violations of the other guarantees. They are `one-fee-per-payment`, `domestic-pays-at-most-domestic-fee`, `foreign-pays-at-most-foreign-fee` and `debit-is-cost-and-fee`. The checker searched up to 2 currencies, 2 accounts and 2 payments, with numbers up to 3 and runs up to 8 steps. These are search results within that scope, not proofs. I report no bugs for them.
