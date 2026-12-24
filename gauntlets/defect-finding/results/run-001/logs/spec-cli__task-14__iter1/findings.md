# Findings

## Bug: `count-matches` broken — `issued` is a single global counter, not per loan

**Guarantee:** `count-matches` — a closed schedule's count equals the number of instalments issued for that loan, numbered from one.

**Cause:** In `Servicer`, `state issued : Natural := 0` takes no loan parameter. Unlike `outstanding(l)` and `stage(l)`, it is shared by all loans. Both `issue` and `issue-last` increment it, and `issue-last` sends `scheduled(l, issued)` with that shared value. Instalment numbers also run across loans, not from one for each loan.

**Trace** (two loans, l1 and l2, each with principal 1 and payment 1):
1. `issue-last(l1)` sends `due(l1, 1, 1)`, then `scheduled(l1, 1)`. `issued` is now 1. This is correct.
2. `issue-last(l2)` sends `due(l2, 2, 1)`, then `scheduled(l2, 2)`.
3. l2 has exactly 1 instalment but its closing says count = 2, so `count-matches` is violated.

`allium-explore` confirms this. It reports `count-matches` and `servicer.count-matches` as failing in 2 steps, at `--size 2 --steps 8`. The fix is to make it `state issued(l : Loan)`.

The other four guarantees showed no violation within the scope searched (2 loans, numbers up to 1, 8 steps). They were not proved. The `issue` action was never taken at that scope, so I did not test it.
