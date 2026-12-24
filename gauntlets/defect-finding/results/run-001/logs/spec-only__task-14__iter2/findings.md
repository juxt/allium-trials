# Findings

## 1. `issued` is a single global counter, not per-loan (breaks `count-matches`)

**Guarantee broken:** `count-matches`. A closing's `count` must equal the number of instalments issued for that loan, numbered from one.

**Cause:** In `Servicer`, `state issued : Natural := 0` is not indexed by loan. Unlike `outstanding(l)` and `stage(l)`, it is shared by every loan. Both `issue` and `issue-last` increment it. `issue-last` then sends `scheduled(l, issued)`, which uses the global value.

**Steps to break it:**
1. Take two loans, A and B, each with principal 1 and payment 1.
2. Run `issue-last` on A. Outstanding(A) = 1 <= payment, so it sends `due(A, 1, 1)` and `scheduled(A, 1)`. Here `issued` = 1. A has one instalment, so this closing is correct.
3. Run `issue-last` on B. It sends `due(B, 2, 1)` and `scheduled(B, 2)`. Here `issued` = 2.
4. B has exactly one instalment, but its closing says `count` = 2. So `count-matches` fails.

The instalment numbering is also wrong. B's only instalment is numbered 2, not 1.

**Fix:** Make the counter per loan: `state issued(l : Loan) : Natural := 0`. Use `issued(l)` in both actions.
