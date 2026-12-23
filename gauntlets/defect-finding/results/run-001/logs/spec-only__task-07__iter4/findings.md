# Findings

## 1. `issue-last` sends the closing before the final instalment and with a stale count

Guarantees broken: `count-matches` and `closes-at-principal`.

Location: `spec.allium:64-70`, action `issue-last`.

```
closings.send(scheduled(l, issued(l)))   -- sent first, with the old counter
issued(l) := issued(l) + 1
instalments.send(due(l, issued(l), outstanding(l)))
```

### Run
1. Take a loan with principal 5 and payment 5. Both are valid, since each must be greater than 0.
2. The stage is `open` and `outstanding` is 5, which is `<= payment`, so `issue-last` fires.
3. It sends `scheduled(l, 0)`, because `issued(l)` is still 0.
4. It then sends `due(l, 1, 5)`.

### Result
- **`count-matches`:** the loan has 1 instalment, but the closing says `count = 0`. In general the closing's count is always one less than the number of instalments issued.
- **`closes-at-principal`:** when the closing is sent, the instalments sent so far total 0 for this loan, not 5. The closing event comes before the last instalment, so the schedule is not at principal at that point.

### Fix
Increment `issued` and send the final instalment first. Then send `closings.send(scheduled(l, issued(l)))`.
