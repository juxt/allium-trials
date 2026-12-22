# Findings

No bugs found that I'm confident of.

- `allium-explore` found no counterexample to any of the five `Charging` guarantees at several scopes. The scopes ranged from 1 to 2 of each type, numbers up to 3, and 4 to 8 steps. It also proved nothing for every size: all ten claims came back "unknown within". The tool also reported that the search was cut short before it covered the scope. This is an absence of evidence, not a proof.
- I checked each guarantee by hand against `Pricing.charge`:
  - Each payment is charged once, because `stage(p)` moves from `new` to `settled`.
  - Each fee is the domestic or foreign fee, or the remainder `cap - used`, whichever is smaller. So it never exceeds the per-currency fee.
  - `used(a)` accumulates exactly the fees sent, so the total never exceeds `cap(a)`. The guard `cap >= used` always holds.
  - The debit is `cost + fee`, using the same `fee(p)` as the fee event.
- `--reads-after-writes` flags that lines 84-86 read `fee(p)` after writing it in the same step. If a step's reads saw the old value (0), the debit, the fee event and `used` would all use 0. They would still agree with each other, so no guarantee would break.
