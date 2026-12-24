# Findings

## 1. `count-matches` is violated by `issue-last` (confirmed by allium-explore, 1-step counterexample)

**Guarantee broken:** `count-matches` — a closing's count equals the number of instalments issued for that loan, numbered from one.

**Run:** one loan with principal 1 and payment 1. The servicer takes `issue-last(l)`. The loan is open and outstanding (1) <= payment (1).

In `issue-last`, `closings.send(scheduled(l, issued(l)))` runs *before* `issued(l) := issued(l) + 1`. The closing therefore carries the count of instalments issued before the final one, which is 0 here. The final instalment is then sent as `due(l, 1, 1)`. The closing says count 0, but the loan has 1 instalment. In general the count is always one less than the true number.

**Fix:** send the closing with `issued(l) + 1`, or send it after the increment.

Checked at the default scope and at `--size 2 --numbers 3 --steps 8`. The other claims showed no violation within those scopes. I found no other bugs I am confident of. Not reached: `servicer.issue` was never taken in the default scope, so the claims were not exercised there on non-final instalments.
