# Findings

## 1. `count-matches` broken: closing count is one too low (confirmed by allium-explore, 1-step counterexample)

**Guarantee:** a closed schedule's count is the number of instalments it issued (`count-matches`).

**Cause:** in `issue-last`, `closings.send(scheduled(l, issued(l)))` runs *before* `issued(l) := issued(l) + 1`, so it uses the count without the final instalment. The final instalment is then sent as number `issued+1`.

**Run:** Loan l with principal 1 and payment 1 (any principal <= payment gives the same result).
1. `issue-last(l)` fires: outstanding 1 <= payment 1.
2. It sends `scheduled(l, 0)`, then `due(l, 1, 1)`.
3. The loan has 1 instalment but the closing says count 0, so the guarantee fails.

In general, a loan with k instalments is closed with count k-1.

**Fix:** increment `issued(l)` first, then send `scheduled(l, issued(l))`. Or send the closing with `issued(l) + 1`.

No other guarantee failed. The tool found no violation of the other four within scope (1 loan, numbers up to 3, 8 steps). Within that scope the `issue` action was never taken, because the numbers were too small for a multi-instalment schedule.
