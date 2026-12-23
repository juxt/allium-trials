# Findings

## 1. `no-empty-instalment` broken: a zero-amount final instalment (checker: "fails", 2 steps)

Guarantee broken: `no-empty-instalment` (every instalment has `m > 0`). It fails for `Book` and for `servicer`.

The guards of `issue` and `issue-last` overlap. `issue` needs `outstanding >= payment`. `issue-last` needs `outstanding <= payment`. When `outstanding == payment`, both are enabled.

Run (loan with principal 1 and payment 1, the world the checker found):
1. `issue(l)`. `outstanding(l) >= payment(l)` (1 >= 1), so it sends `due(l,1,1)` and sets `outstanding := 0`. The stage stays `open`.
2. `issue-last(l)`. `stage == open` and `0 <= 1`, so it sends `due(l,2,0)`, an instalment of 0. It then closes the loan and sends `scheduled(l,2)`.

The same happens whenever the principal is an exact multiple of the payment. After the last full payment the remaining balance is 0, so the closing instalment is empty.

Fix: make `issue` require `outstanding > payment` (strict). Then `issue-last` takes the exact-multiple case and sends a final instalment equal to the payment.

The other guarantees showed "no violation within" the derived scope (1 loan, numbers up to 1, 6 steps). That is a bounded search, not a proof. I did not run wider scopes.
