# Findings

## Bug: `count-matches` broken — `issued` is one counter shared by all loans

Guarantee broken: `count-matches` (a closed schedule's count is the number of instalments issued for that loan, numbered from one). Also the "numbered from one" per-loan numbering.

Cause: `state issued : Natural := 0` in `Servicer` is not keyed by loan (unlike `outstanding(l)` and `stage(l)`). Every `issue` and `issue-last` increments the same counter, across all loans.

Run (checker: `allium-explore spec.allium --size Loan=2 --numbers 3 --steps 8`; `count-matches` and `servicer.count-matches` fail, 2 steps):
1. Loans A and B both exist. Each has payment ≥ principal, so `issue-last` applies.
2. `issue-last(A)` sends `due(A, 1, ·)` and `scheduled(A, 1)`. A has 1 instalment, count 1, which is correct.
3. `issue-last(B)` sends `due(B, 2, ·)` and `scheduled(B, 2)`. B has 1 instalment but its closing says count 2.

Fix: make it `issued(l : Loan)`.

The default scope uses one loan, so the default run reports "no violation within" for this claim. The failure appears only with two or more loans.

Other guarantees (`never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment`, `no-empty-instalment`): no violation found, but none is proved, and the search covered only 2 loans.
