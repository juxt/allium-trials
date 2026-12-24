# Findings

## Bug: `count-matches` violated by `issue-last` (off-by-one)

Guarantee: a closed schedule's count is the number of instalments issued for the loan (`count-matches`).

In `issue-last`, `closings.send(scheduled(l, issued(l)))` runs *before* `issued(l)` is incremented and the final instalment is sent. The closing therefore records one fewer than the number of instalments issued.

Steps (confirmed with `allium-explore`, a 1-step counterexample):
1. Take a loan with principal 1 and payment 1. This is the smallest case. Any loan whose principal is at most its payment behaves the same way.
2. Fire `issue-last` for that loan. It sends `scheduled(l, 0)` and `due(l, 1, 1)`.
3. The loan now has 1 instalment, but the closing says count 0, so `count-matches` fails.

The same happens for any loan. For example, with principal 5 and payment 2, the closing says 2 and 3 instalments are sent.

Fix: increment `issued(l)` first, then send `scheduled(l, issued(l))`.

No other bugs were found. The other guarantees held in the explored scope (1 loan, numbers up to 4, 8 steps). `issue`'s redundant guard `>` plus `>=` is harmless.
