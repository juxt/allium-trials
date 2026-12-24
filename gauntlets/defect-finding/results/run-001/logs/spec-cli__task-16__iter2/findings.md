# Findings

## Bug: zero-value final instalment when principal is a multiple of payment
**Guarantee broken:** `no-empty-instalment` (every instalment has `m > 0`); confirmed by `allium-explore` (shortest counterexample: 2 steps, for both `no-empty-instalment` and `servicer.no-empty-instalment`).

**Cause:** `issue` and `issue-last` both are enabled when `outstanding(l) == payment(l)`. `issue` doesn't close the loan, so it leaves `outstanding = 0` with `stage = open`. `issue-last` is then still enabled (`0 <= payment`).

**Run:** loan with principal 1, payment 1 (stage open, outstanding 1).
1. `issue(l)`: sends `due(l,1,1)`, outstanding becomes 0, stage stays open.
2. `issue-last(l)`: sends `due(l,2,0)`, a zero-amount instalment. The loan closes with count 2.

The totals still equal the principal, but the schedule has an empty instalment. The fix is to make `issue` require `outstanding(l) > payment(l)`.
