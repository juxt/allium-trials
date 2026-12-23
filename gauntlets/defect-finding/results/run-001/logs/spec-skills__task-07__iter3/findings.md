# Findings

## 1. `count-matches` is broken by an off-by-one in `Servicer.issue-last`

**Guarantee broken:** `Schedules.count-matches`. A closed schedule's count is the number of instalments it issued. The same failure shows as `servicer.count-matches`.

**Cause:** `issue-last` sends `closings.send(scheduled(l, issued(l)))` *before* it runs `issued(l) := issued(l) + 1`. The closing therefore carries the count from before the final instalment. The final instalment is still sent, so the loan has `issued + 1` instalments.

**Run (1 step, the shortest the checker found):**
1. Take a loan with principal 1 and payment 1. Its stage is `open`, `issued` is 0 and `outstanding` is 1.
2. `issue-last(l)` fires, since `outstanding <= payment`. It sends `scheduled(l, 0)` and then `due(l, 1, 1)`.
3. The loan now has 1 instalment but a closing with count 0, so `count == c.count` is false.

The same thing happens for any loan. After k regular instalments, the closing says k but k+1 instalments exist.

**Checker:** `allium-explore spec.allium` printed `count-matches fails (1 steps)` and `servicer.count-matches fails (1 steps)`.

**Fix (not applied):** move the increment above the `closings.send`, or send `issued(l) + 1`.

## Other claims
The other guarantees show "no violation within" the derived scope only: 1 Loan, numbers up to 1, runs up to 6 steps. I did not run a wider scope, and I have no confirmed bug for them.
- The ledger says `servicer.issue` was never taken in any run at that scope.
- The conjunct `outstanding(l) >= payment(l)` in `issue` is redundant, because `outstanding > payment` already implies it. It is harmless.
