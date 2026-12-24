# Findings

## 1. `count-matches` broken: `issued` is a single global counter, not per loan

**Guarantee broken:** `count-matches`. A closed schedule's count must equal the number of instalments issued for that loan, numbered from one.

**Cause:** In `Servicer`, `state issued : Natural := 0` takes no loan parameter, unlike `outstanding(l)` and `stage(l)`. Both `issue` and `issue-last` increment it for every loan. The instalment number and the `scheduled(l, issued)` count therefore come from a counter shared by all loans.

**Steps to break it:**
1. Take two loans, A and B, each with principal 1 and payment 1.
2. Run `issue-last` on A. `issued` becomes 1. It sends `due(A, 1, 1)` and `scheduled(A, 1)`. This is correct.
3. Run `issue-last` on B. `issued` becomes 2. It sends `due(B, 2, 1)` and `scheduled(B, 2)`.
4. B has exactly one instalment in `instalments.sent`, but its closing says count 2. `count-matches` fails.

Interleaving breaks it too. With A at principal 2 and payment 1, issue A's first instalment, then B's, then A's last. A's instalment numbers are 1 and 3, and its closing count is 3, but A has only 2 instalments.

The fix is to make `issued` per-loan, as `issued(l)`.
