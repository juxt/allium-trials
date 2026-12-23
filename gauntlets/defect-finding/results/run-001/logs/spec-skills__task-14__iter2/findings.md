# Findings

## 1. `count-matches` broken: `issued` is one counter shared by all loans

Guarantee broken (`Schedules.count-matches`): "A closed schedule's count is the number of instalments it issued, numbered from one."

Cause: in `Servicer`, `state issued : Natural := 0` is not keyed by loan. Both actions do `issued := issued + 1` and use it as the instalment number and as the closing count. The counter therefore counts instalments across all loans.

Run (two loans, l1 and l2, each with payment >= principal, so each closes in one instalment):
1. `issue-last(l1)` sends `due(l1, 1, principal(l1))` and `scheduled(l1, 1)`. `issued` is now 1. The claim holds so far.
2. `issue-last(l2)` sends `due(l2, 2, principal(l2))` and `scheduled(l2, 2)`.

l2 has exactly one instalment, but its closing says count 2. The same run numbers l2's first instalment 2 instead of 1.

Checker output (`allium-explore spec.allium --size 2 --steps 8`): `count-matches` is `fails` in 2 steps. `servicer.count-matches` fails in 2 steps too. Both runs are the shortest counterexample.

Fix: make it per loan, `state issued(l : Loan) : Natural := 0`, and use `issued(l)` throughout.

## Other claims

`never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment` and `no-empty-instalment` read "no violation within" the scope (up to 2 loans, 8 steps). They are not proved. I found no bug in them, so I report none.
