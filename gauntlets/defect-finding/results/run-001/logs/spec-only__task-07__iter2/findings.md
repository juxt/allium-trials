# Findings

## 1. `count-matches` is violated: the closing's count is one short

**Guarantee broken:** `count-matches`. It says a closed schedule's count is the number of instalments issued, numbered from one.

**Cause:** In `issue-last` (spec.allium:63-71), `closings.send(scheduled(l, issued(l)))` runs before `issued(l) := issued(l) + 1`. The closing therefore carries the number of instalments issued before the last one. The last instalment is then sent, so the loan has one more instalment than the closing's count.

**Steps:**
1. Take a loan with principal 1 and payment 1. Its stage is open, outstanding is 1 and issued is 0.
2. `issue` does not fire, because outstanding > payment is false.
3. `issue-last` fires, because outstanding (1) <= payment (1). It sends `scheduled(l, 0)`. It then sets issued to 1 and sends `due(l, 1, 1)`.
4. Now `instalments-of(instalments, l) |> count` is 1, but the closing's count is 0. `count-matches` fails.

The same happens for any loan. With principal 25 and payment 10, `issue` runs twice. `issue-last` then sends `scheduled(l, 2)` followed by three instalments in total, so the count is 2 and the actual number is 3.

**Fix:** Increment `issued` before sending the closing, or send `scheduled(l, issued(l) + 1)`.
