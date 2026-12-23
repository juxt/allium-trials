# Findings

## Bug: `count-matches` fails because `issued` is one counter shared by all loans

**Guarantee broken:** `count-matches`. A closed schedule's count is the number of instalments issued for that loan, numbered from one.

**Cause:** `Servicer` declares `state issued : Natural := 0`. It is not keyed by loan, unlike `outstanding(l)` and `stage(l)`. Every loan therefore shares one counter. Both `issue` and `issue-last` use `issued + 1` as the instalment number, and `issue-last` also uses it as the closing's `count`.

**Counterexample** (found by `allium-explore`, 2 steps, `--size Loan=2`):
1. Take loans l1 (principal 1, payment 1) and l2 (principal 1, payment 1). `issue-last(l1)` sends `due(l1, 1, 1)` and `scheduled(l1, 1)`. `issued` becomes 1.
2. `issue-last(l2)` sends `due(l2, 2, 1)` and `scheduled(l2, 2)`. `issued` becomes 2.

l2 has exactly one instalment, but its closing says `count = 2`. This breaks `count-matches`. The same loan's instalment is also numbered 2, not 1, so the "numbered from one" requirement fails too.

**Fix:** key the counter by loan, as `issued(l)`.

The other four guarantees showed no violation within the scope (2 loans, numbers up to 3, 8 steps). They are not proved for every size.
