# Findings

## Bug: zero-value instalment breaks `no-empty-instalment`

Guarantee broken: `no-empty-instalment` (every instalment has m > 0). The checker confirms it fails, in a 2-step counterexample, for both `Book` and `servicer`.

Steps (loan l with principal 1 and payment 1, or any loan whose principal is a multiple of its payment):
1. `issue(l)`. The guard `outstanding >= payment` holds (1 >= 1). It sends `due(l,1,1)` and sets outstanding to 0. The stage stays `open`.
2. `issue-last(l)`. The guard `stage == open and outstanding <= payment` holds (0 <= 1). It sends `due(l,2,0)`, an instalment of 0, and closes the loan.

Cause: `issue` is allowed when `outstanding == payment`, and it leaves the loan open with nothing outstanding. `issue-last` then fires with outstanding 0.

Fix: make `issue` require `outstanding > payment`, so that `issue-last` takes the exact-fit case. Alternatively, have `issue` close the loan when outstanding reaches 0.

No other guarantee failed within the searched scope (size 2, numbers up to 2, 8 steps).
