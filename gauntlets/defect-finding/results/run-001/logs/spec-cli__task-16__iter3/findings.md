# Findings

## Bug: zero-value final instalment when the principal is an exact multiple of the payment

**Guarantee broken:** `no-empty-instalment` (every instalment has m > 0). The checker confirms this with a 2-step counterexample.

**Cause:** `issue` is enabled when `outstanding(l) >= payment(l)`, and `issue-last` when `outstanding(l) <= payment(l)`. When `outstanding == payment`, both are enabled, so the choice between them is open. `issue` leaves the loan open with `outstanding = 0`. `issue-last` is then still enabled, because `0 <= payment`. It sends `due(l, n, 0)` and closes the schedule.

**Run:** Take a loan with principal 1 and payment 1.
1. `issue(l)` sends `due(l, 1, 1)`. Now outstanding is 0 and the stage is still open.
2. `issue-last(l)` sends `due(l, 2, 0)`, a zero instalment, and then `scheduled(l, 2)`.

The totals still equal the principal. But the schedule contains an empty instalment, so `no-empty-instalment` fails.

**Fix:** Make `issue` require `outstanding(l) > payment(l)`. Alternatively, make `issue-last` require `outstanding(l) > 0`.

No other bugs found within the scope searched (size 2, numbers up to 2, 8 steps).
