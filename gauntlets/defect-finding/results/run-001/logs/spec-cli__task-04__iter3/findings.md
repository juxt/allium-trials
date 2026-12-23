# Findings

## Bug 1: `fees-within-cap` is broken. The fee is fixed at quote time but `used` is only updated at settle time.

**Guarantee broken:** `fees-within-cap` (`Account |> all(a -> fees-paid(fees, a) <= cap(a))`). It also breaks the stated rule that once the cap is reached, further payments are charged only what is left under it.

**Cause:** `quote` computes `fee(p)` from `cap - used(from(p))`. `used` only grows in `settle`. Several payments from the same account can therefore be quoted while `used` is still 0, and each one sees the full remaining headroom. `settle` then charges the stored fee without checking it again, so the total fees charged can exceed the cap.

**Counterexample.** `allium-explore spec.allium --size 2 --numbers 3 --steps 8` finds it in 4 steps. Setup: one currency c1, one account a1 (ccy c1, cap 1, domestic-fee 1, foreign-fee 1), and payments p1 and p2, both from a1 in c1 with cost 1.
1. `quote(p1)`: used = 0, headroom is 1 >= 1, so fee(p1) = 1.
2. `quote(p2)`: used is still 0, so fee(p2) = 1.
3. `settle(p2)`: charges 1 and sets used(a1) = 1.
4. `settle(p1)`: charges 1 more and sets used(a1) = 2.

Total fees for a1 are 2, which is above cap 1. Both `Pricing` and `Bank` (`production`) show the violation.

**Fix:** compute the fee at settle time, or recompute `min(fee, cap - used)` in `settle`. Alternatively, reserve the fee against `used` at quote time.

The other claims showed no violation within the scope searched: instances up to 2 currencies, 2 accounts and 2 payments, numbers up to 3, and runs up to 8 steps. They were not proved for all sizes, so I report no bug for them.
