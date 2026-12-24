# Findings

## Bug: `no-empty-instalment` broken when principal is a multiple of payment
Guarantee: `no-empty-instalment` (every instalment has m > 0). Checker: "fails", 2 steps (also for `servicer.no-empty-instalment`).

Cause: `issue` (guard `outstanding >= payment`) and `issue-last` (guard `outstanding <= payment`) overlap at `outstanding == payment`, and `issue-last` never checks that `outstanding > 0`; `issue` doesn't close the stage when it reaches 0.

Run: Loan l with principal 1, payment 1.
1. `issue(l)`: outstanding 1 >= 1, sends due(l,1,1); outstanding becomes 0; stage still open.
2. `issue-last(l)`: stage open and 0 <= 1, sends due(l,2,0), an instalment of 0, then closes.

The zero instalment breaks `no-empty-instalment`. Totals still balance, and `count-matches` counts the extra instalment, so those guarantees still hold. Fix: have `issue` require `outstanding > payment`, so `issue-last` handles `outstanding == payment`, or have `issue-last` require `outstanding > 0`.

The other guarantees show "no violation within" the derived scope (1 loan, 6 steps), which is not a proof. The checker found no other failures.
