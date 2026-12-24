# Findings

## 1. `count-matches` broken: closing count is one too low

**Guarantee:** `count-matches` — a closing's `count` equals the number of instalments issued for that loan.

**Cause:** In `issue-last`, `closings.send(scheduled(l, issued(l)))` runs *before* `issued(l) := issued(l) + 1`. The closing therefore records the count excluding the final instalment, which is sent in the same step.

**Run (loan l, principal 1, payment 1; shortest, 1 step):**
1. Initial state: `stage = open`, `outstanding = 1`, `issued = 0`.
2. `issue-last(l)` fires, because `outstanding <= payment`.
3. It sends `scheduled(l, 0)`, then sends `due(l, 1, 1)`.
4. Result: the loan has 1 instalment but the closing says count 0, so `count-matches` fails.

The same happens for any loan. The closing's count is always the number of instalments minus one.

**Fix:** Increment `issued` before sending the closing, or send `issued(l) + 1`.

`allium-explore` reports this failure for both `count-matches` and `servicer.count-matches`. It found no violation of the other guarantees within the scope I searched. I did not prove those guarantees for every size.
