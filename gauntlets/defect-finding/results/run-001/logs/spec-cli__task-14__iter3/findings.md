# Findings

## Bug: `issued` is one global counter, not per loan — breaks `count-matches`

Guarantee broken: `count-matches` (a closed schedule's count equals the number of instalments issued for that loan, numbered from one). The checker also reports it failing, in 2 steps, in both `count-matches` and `servicer.count-matches`.

Cause: `state issued : Natural := 0` is not keyed by loan. `issue` and `issue-last` both increment it across all loans. Instalment numbers and `scheduled(l, issued)` therefore count instalments of every loan.

Steps (two loans l1 and l2, each with payment >= principal):
1. `issue-last(l1)` sends `due(l1, 1, principal(l1))` and `scheduled(l1, 1)`. This is consistent, and `issued` is now 1.
2. `issue-last(l2)` sends `due(l2, 2, principal(l2))` and `scheduled(l2, 2)`.

Loan l2 has exactly one instalment but its closing says count 2. Its instalment is also numbered 2, not 1. `count-matches` fails.

Fix: key the counter by loan, as `issued(l : Loan) : Natural := 0`.

No other bug found. The other four guarantees showed no violation within the search scope, which was 2 loans and 8 steps. They are not proved for every size.
