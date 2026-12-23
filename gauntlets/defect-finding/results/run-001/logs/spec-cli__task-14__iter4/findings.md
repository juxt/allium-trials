# Findings

## 1. `count-matches` broken: instalment counter `issued` is shared across all loans

**Guarantee broken:** `count-matches` — a closed schedule's count equals the number of instalments issued for that loan, numbered from one.

**Cause:** `state issued : Natural := 0` in `Servicer` is not keyed by loan. Both `issue` and `issue-last` increment one global counter. The instalment number `n` and the closing `count` are taken from it, not from a per-loan count.

**Run (confirmed by `allium-explore`, shortest counterexample is 2 steps):**
1. Take two loans, `l1` and `l2`, each with principal 1 and payment 1.
2. `issue-last(l1)` sends `due(l1, 1, 1)` and `scheduled(l1, 1)`. `issued` is now 1.
3. `issue-last(l2)` sends `due(l2, 2, 1)` and `scheduled(l2, 2)`. `issued` is now 2.

`l2` has exactly one instalment, but its closing says `count = 2`. Its instalment is numbered 2, not 1. The same happens when one loan's instalments interleave with another's.

**Fix:** make `issued` per loan, as `state issued(l : Loan) : Natural := 0`, and index it in both actions.

## Other claims
`never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment` and `no-empty-instalment` found no violation within the scope (2 loans, numbers up to 3, 8 steps). I found no bug in them.
