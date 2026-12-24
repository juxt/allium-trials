# Findings

## Bug: `fees-within-cap` is broken (checker: "fails", 4 steps; also `production.fees-within-cap`)

Guarantee broken: `Charging.fees-within-cap` — the fees an account pays never exceed `cap(a)`.

Cause: `Pricing.quote` computes `fee(p)` from `used(from(p))` when the payment is quoted. `used` is only increased later, in `settle`. Several payments from the same account can be quoted before any is settled. Each then sees the full remaining headroom, and `settle` charges the quoted fee without checking it again.

Run (found by `allium-explore --scope thorough`):
- Instance: one account a1 with cap 1, domestic-fee 1, foreign-fee 1. Payments p1 and p2 are both from a1, in a1's own currency, with cost 1.
1. `quote(p1)`: used = 0, so fee(p1) = 1.
2. `quote(p2)`: used is still 0, so fee(p2) = 1.
3. `settle(p2)`: charges 1, so used(a1) = 1.
4. `settle(p1)`: charges 1 again, so used(a1) = 2.

Total fees for a1 are 2, which is more than cap 1.

Fix direction: compute the fee at settle time, or re-clamp it against `used` there.

The other guarantees showed no violation within the scope (`thorough`: 2 Currency, 1 Account, 2 Payment, numbers up to 3, 12 steps). That is a bounded search, not a proof. `debits` and `fees` are declared unbounded queues.
