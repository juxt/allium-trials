# Findings

## Bug: `count-matches` broken by `issue-last` (checker: "fails", 1 step; also `servicer.count-matches`)

Guarantee: a closed schedule's count equals the number of instalments issued for that loan (numbered from one).

In `Servicer.issue-last`, the closing is sent with `scheduled(l, issued(l))` *before* `issued(l)` is incremented, and the final instalment is sent after. So the closing's count omits the last instalment.

Run: loan L with principal 5, payment 5 (any principal <= payment). Step 1: `issue-last(L)` sends `scheduled(L, 0)` and `due(L, 1, 5)`. The instalments for L number 1, but `c.count` is 0.

For a longer schedule (principal 10, payment 4: issue, issue, issue-last) the closing says count 2 but 3 instalments were sent.

Fix: send `scheduled(l, issued(l) + 1)`, or increment `issued` first.

The other guarantees showed "no violation within" at sizes up to 2 loans, numbers up to 3 and 8 steps. That is not a proof, and I found no bug in them.
