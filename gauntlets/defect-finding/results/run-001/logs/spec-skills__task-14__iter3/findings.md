# Findings

## Bug: `count-matches` broken. The instalment counter `issued` is shared by all loans

**Guarantee broken:** `count-matches`. A closed schedule's count is the number of instalments it issued, numbered from one. The same guarantee fails as `servicer.count-matches`.

**Cause:** In `Servicer`, `state issued : Natural := 0` is not keyed by loan. Every loan shares one counter. `issue` and `issue-last` both do `issued := issued + 1`. They then use the global value as the instalment number and as `count` in `scheduled(l, issued)`.

**Run (checked with `allium-explore spec.allium --size 2 --numbers 3 --steps 8`, which reports the failure at 2 steps):**
1. There are two loans, `l1` and `l2`, each with principal 1 and payment 1.
2. `issue-last(l1)` runs. `issued` becomes 1, `due(l1, 1, 1)` is sent and `scheduled(l1, 1)` is sent. This closing is correct.
3. `issue-last(l2)` runs. `issued` becomes 2, `due(l2, 2, 1)` is sent and `scheduled(l2, 2)` is sent.

`l2` has exactly one instalment, but its closing says `count = 2`. Its instalment is also numbered 2, not 1. Fix: key the counter by loan, as `issued(l : Loan)`.

The other guarantees (`never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment`, `no-empty-instalment`) showed no violation within the scope I searched. That scope was up to 2 loans, numbers up to 3, 8 steps. It is not a proof.
