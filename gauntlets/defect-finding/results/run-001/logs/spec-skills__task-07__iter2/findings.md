# Findings

## 1. `count-matches` broken: the closing's count omits the final instalment

**Guarantee:** `Schedules.count-matches`: "A closed schedule's count is the number of instalments it issued, numbered from one."
The checker reports `count-matches` and `servicer.count-matches` as `fails (1 steps)`.

**Run (one step):**
1. Take a loan with principal 1 and payment 1. The same happens for any loan whose principal is at most its payment.
2. `Servicer.issue-last(l)` fires. `stage(l) == open`, and `outstanding(l) = 1 <= payment(l)`.
3. The action first sends `closings.send(scheduled(l, issued(l)))`, which is `scheduled(l, 0)`. `issued(l)` has not been incremented yet.
4. It then increments `issued(l)` to 1 and sends `due(l, 1, 1)`.
5. The loan now has 1 instalment, but its closing says `count = 0`.

**Generalisation:** for any loan the closing's count is one less than the number of instalments sent, because it is read before the last instalment is counted. A loan that goes through `issue` k times and then `issue-last` ends with k+1 instalments and `count = k`.

**Fix:** increment `issued(l)` before sending the closing, or send `scheduled(l, issued(l) + 1)`.

## Checked, no bug found
The other four guarantees (`never-beyond-principal`, `closes-at-principal`, `no-instalment-above-payment`, `no-empty-instalment`) read "no violation within" the scope.

- The scope was `--scope fast`: 1 Loan, numbers up to 2, 8 steps.
- None of these was proved. The proof attempts left open obligations for both actions.
- I report no bug for them.
