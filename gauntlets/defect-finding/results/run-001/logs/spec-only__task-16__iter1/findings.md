# Findings

## 1. `no-empty-instalment` broken: a zero-value final instalment is issued when principal is an exact multiple of payment

The guards of `issue` and `issue-last` overlap at `outstanding(l) == payment(l)`. `issue` uses `>=` and `issue-last` uses `<=`. When `issue` fires at that point, it leaves `outstanding(l) = 0` and `stage(l)` still `open`. `issue-last` then fires, because `0 <= payment(l)`, and sends `due(l, n, 0)`.

Steps:
1. Let `principal(L) = 2` and `payment(L) = 1`. Both values are positive, as the filters require.
2. `issue(L)` runs with outstanding 2 >= 1. It sends `due(L, 1, 1)`, and outstanding becomes 1.
3. `issue(L)` runs again, because outstanding 1 >= 1 and the stage is open. It sends `due(L, 2, 1)`, and outstanding becomes 0. The stage stays `open`.
4. `issue-last(L)` runs, because the stage is open and 0 <= 1. It sends `due(L, 3, 0)`, then closes the schedule and sends `scheduled(L, 3)`.

The instalment `due(L, 3, 0)` has `m = 0`, so `no-empty-instalment` (`i.m > 0`) is violated.

The same run also shows the final instalment is "whatever principal remains" and can be 0. The totals and the count are still consistent (`count-matches` holds with 3), so only the no-empty-instalment guarantee breaks.

The same flaw appears at the start of a loan when `principal == payment`. `issue-last` can fire straight away with a full-size instalment, or `issue` can fire first and leave the empty instalment behind.

Fix: make the guard of `issue` strict (`outstanding(l) > payment(l)`), so that a remainder equal to the payment is handled only by `issue-last`.
