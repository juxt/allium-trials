# Findings

All three bugs share one root cause in `Pricing.quote`: when the remaining headroom (`cap - used`) is below the
normal fee, both branches set `fee(p) := cap(from(p))` (the whole cap) instead of `cap(from(p)) - used(from(p))`
(what is left under the cap). `used` is then increased by that over-large fee. Fix: use `cap - used` in both
`false ->` branches. Confirmed with `allium-explore spec.allium --size 2 --numbers 3 --steps 8`.

## 1. `fees-within-cap` broken
Guarantee: the fees an account pays never exceed its cap.
Steps: account a1 (cap 1, domestic-fee 1), payments p1, p2 in a1's currency, each cost 1.
1. quote(p1): headroom 1 >= 1, fee(p1)=1, used=1.
2. quote(p2): headroom 0 < 1, so fee(p2) := cap = 1 (should be 0), used=2.
3. settle(p2), then 4. settle(p1): fees charged total 2 > cap 1.

## 2. `domestic-pays-at-most-domestic-fee` broken
Guarantee: a domestic payment is charged at most the domestic fee.
Steps: a1 (cap 3, domestic-fee 2), p1 and p2 domestic, cost 1.
1. quote(p1): fee 2, used 2.
2. quote(p2): headroom 1 < 2, so fee(p2) := cap = 3 > domestic-fee 2.
3. settle(p2): charged(p2, a1, 3) breaks the guarantee (debit is 4).

## 3. `foreign-pays-at-most-foreign-fee` broken
Guarantee: a foreign-currency payment is charged at most the foreign fee.
Steps: a1 (cap 2, domestic-fee 2, foreign-fee 1); p1 domestic, p2 in another currency, cost 1.
1. quote(p1): fee 2, used 2.
2. quote(p2): headroom 0 < 1, so fee(p2) := cap = 2 > foreign-fee 1.
3. settle(p2): charged(p2, a1, 2) breaks the guarantee.

No violations were found for `one-fee-per-payment` or `debit-is-cost-and-fee` within the scope searched
(2 of each type, numbers up to 3, 8 steps). These are not proved for every size.
