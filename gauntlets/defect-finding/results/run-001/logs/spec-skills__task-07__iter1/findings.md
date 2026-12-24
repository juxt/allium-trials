# Findings

## 1. `count-matches` broken: closing count is off by one (checker: `fails (1 steps)`, also `servicer.count-matches`)

Guarantee (`Schedules.count-matches`): a closed schedule's count equals the number of instalments issued for the loan, numbered from one.

Cause: in `Servicer.issue-last`, `closings.send(scheduled(l, issued(l)))` runs *before* `issued(l) := issued(l) + 1` and before the final instalment is sent. The closing therefore carries the count without the last instalment.

Run (1 step): loan l1 with principal 1 and payment 1 (stage open, issued 0). `issue-last(l1)` sends `scheduled(l1, 0)` and `due(l1, 1, 1)`. The loan has 1 instalment but the closing says count 0. For any loan, count is one less than the instalments sent.

Fix: send the closing with `issued(l) + 1`, or increment `issued` first.

## Other claims
`never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment` and `no-empty-instalment` show "no violation within" at sizes up to 2 loans, numbers up to 3 and 8 steps. They are not proved, and I found no counterexample by reading the spec.
