# Findings

## Bug: `no-empty-instalment` broken (checker: "fails", 2 steps; also `servicer.no-empty-instalment`)

Guarantee: every instalment has `m > 0`.

Cause: `issue` is enabled when `outstanding(l) >= payment(l)`, so it also fires when they are equal. It leaves `outstanding = 0` and `stage = open`. `issue-last` is then enabled, because `0 <= payment(l)`. It sends `due(l, n, 0)`, a zero-value instalment, and closes the loan.

Steps (loan with principal 1, payment 1):
1. `issue(l)` sends `due(l, 1, 1)`. Now `outstanding = 0` and `stage = open`.
2. `issue-last(l)` sends `due(l, 2, 0)`. This breaks `no-empty-instalment`. It also puts a spurious extra instalment in the schedule, though `count-matches` still holds because the count includes it.

Fix: make `issue` require `outstanding(l) > payment(l)`. Alternatively, make `issue-last` require `outstanding(l) > 0`.

The other guarantees showed "no violation within" at the default scope (1 Loan, 6 steps). They are not proved.
