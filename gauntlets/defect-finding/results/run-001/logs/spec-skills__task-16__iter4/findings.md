# Findings

## Bug 1: a zero-amount final instalment breaks `no-empty-instalment`

The checker reports `no-empty-instalment` and `servicer.no-empty-instalment` as **fails (2 steps)**.

**Guarantee broken:** `no-empty-instalment` (every instalment has `m > 0`).

**Cause:** the guards of `issue` and `issue-last` overlap. `issue` needs `outstanding >= payment`. `issue-last` needs `outstanding <= payment`. Both are enabled when `outstanding == payment`. `issue` does not close the loan, so a loan whose remaining balance equals one payment can take `issue` and stay open with `outstanding == 0`. `issue-last` is still enabled after that, because `0 <= payment` and the stage is still `open`. It then sends `due(l, n, 0)`.

**Steps:**
1. Take a loan with principal 1 and payment 1. This is the world the checker built.
2. Fire `issue(l)`. It sends `due(l, 1, 1)`, and `outstanding` becomes 0. The stage stays `open`.
3. Fire `issue-last(l)`. It sends `due(l, 2, 0)`, which is an empty instalment. It then closes the loan and sends `scheduled(l, 2)`.

The run is not limited to the zero-amount instalment. The schedule is also one instalment longer than needed.

**Fix:** make `issue` require `outstanding > payment`. Alternatively, make `issue` close the loan when it leaves nothing outstanding.

## Not found
The other guarantees showed "no violation within" the derived scope of 1 loan and 6 steps. That is not a proof. The checker could not prove them for every size.
