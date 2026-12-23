# Findings

No bugs found.

I ran `allium-explore spec.allium` at the derived scope and at the `thorough` scope (sizes 2, numbers up to 3, 8 steps). Neither run found a counterexample to any of the five `Charging` guarantees, either on the contract or on `production`. The two queue-prefix claims were proved, but vacuously. The five `Charging` guarantees were not proved for every size, so their verdicts hold only within the scope searched.

I also checked `Pricing.charge` by hand.
- It only fires while `used <= cap`, and it charges `min(fee, cap - used)`. So `used` never exceeds `cap`, and the fee total stays within the cap.
- `stage` moves from `new` to `settled`, so each payment is charged at most once.
- The fee chosen matches the domestic or foreign case, and it is never above that case's fee.
- The debit equals `cost + fee`, taken from the same `fee(p)` value as the fee event.
