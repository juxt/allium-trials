# Findings

## 1. `count-matches` broken: closing count is off by one (`issue-last`, spec.allium:63-71)

**Guarantee broken:** `count-matches`. A closed schedule's count must equal the number of instalments issued for that loan.

**Cause:** `issue-last` sends `closings.send(scheduled(l, issued(l)))` *before* it runs `issued(l) := issued(l) + 1` and sends the final instalment. The closing therefore reports the count without the last instalment.

**Trace:**
1. Take a loan with principal 5 and payment 5 (or principal 7 and payment 5).
2. Case principal 5, payment 5: `stage = open`, `outstanding = 5 <= payment`, so `issue-last` fires immediately.
   - It sends `scheduled(l, 0)`, because `issued(l)` is 0 at that point.
   - It then sets `issued = 1` and sends `due(l, 1, 5)`.
3. `instalments-of(instalments, l) |> count` is 1, but the closing's `count` is 0. `count-matches` is false.

With principal 7 and payment 5, `issue` sends `due(l, 1, 5)` and then `issue-last` sends `scheduled(l, 1)` followed by `due(l, 2, 2)`. The count is 1 and there are 2 instalments, so the guarantee fails again.

**Fix:** increment `issued(l)` before sending the closing, or send `scheduled(l, issued(l) + 1)`.
