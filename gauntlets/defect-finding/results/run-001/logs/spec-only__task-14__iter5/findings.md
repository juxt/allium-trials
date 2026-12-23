# Findings

## 1. `count-matches` broken: `issued` is a single global counter, not per loan

**Guarantee broken:** `count-matches`. A closed schedule's count must equal the number of instalments issued for that loan, numbered from one.

**Cause:** In `Servicer`, `state issued : Natural := 0` takes no loan parameter. Compare `outstanding(l)` and `stage(l)`, which are per loan. Both `issue` and `issue-last` increment this one counter and use it for the instalment number `n` and for `closings.send(scheduled(l, issued))`. Loans therefore share one sequence of numbers.

**Trace:**
1. Two loans, A and B, each with principal 1 and payment 1.
2. `issue-last(A)` runs because `outstanding(A) = 1 <= payment(A)`. `issued` becomes 1. It sends `due(A, 1, 1)` and `scheduled(A, 1)`. Loan A is correct.
3. `issue-last(B)` runs. `issued` becomes 2. It sends `due(B, 2, 1)` and `scheduled(B, 2)`.
4. `instalments-of(instalments, B)` contains one instalment, but the closing says `count == 2`. `count-matches` is violated.
5. Instalment B is also numbered 2, not 1, so it is not "numbered from one".

The same thing happens when the loans interleave. For example, A (principal 2, payment 1) issues once, then B issues once, then A closes with count 3 although A has only 2 instalments.

**Fix:** Make the counter per loan: `state issued(l : Loan) : Natural := 0`, and use `issued(l)` in both actions.

No other guarantee fails. The other four hold:
- The `issue` guard keeps instalments at or below the payment.
- `issue-last` sends the exact remainder, which is positive because `stage` is open and `outstanding > 0`.
- The totals therefore equal the principal at closing and never exceed it.
