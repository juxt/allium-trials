# Findings

## 1. `count-matches` is broken by `issue-last` (off by one)

**Guarantee broken:** `count-matches`. A closing's count must equal the number of instalments issued for the loan.

**Cause:** In `issue-last` (spec.allium:63-71), `closings.send(scheduled(l, issued(l)))` runs before `issued(l) := issued(l) + 1`. The closing therefore carries the count of instalments issued *before* the final one. The final instalment is sent right after it.

**Steps:**
1. Take a loan with principal 5 and payment 10, or any loan that fits in a single instalment.
2. `stage` is `open`, `outstanding` is 5 and `issued` is 0. `issue-last` is enabled because 5 <= 10.
3. `issue-last` sends `scheduled(l, 0)`. It then sets `issued` to 1 and sends `due(l, 1, 5)`.
4. The history now has one instalment for `l`, but the closing says `count = 0`. `count-matches` requires 1, so it fails.

The same thing happens for multi-instalment loans. With principal 25 and payment 10, `issue` sends two instalments. `issue-last` then sends `scheduled(l, 2)` and a third instalment. The closing says 2 and the real count is 3.

The fix is to increment `issued(l)` before sending the closing, or to send `scheduled(l, issued(l) + 1)`.
