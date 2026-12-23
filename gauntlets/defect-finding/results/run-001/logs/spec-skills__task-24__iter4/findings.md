# Findings

No bugs found. I checked every guarantee of `Schedules` by hand against `issue` and `issue-last`. I also ran `allium-explore` at the derived scope and at `--size 2 --numbers 3 --steps 8`, and neither run found a violation.

- `issue` fires only when outstanding > payment, so each instalment sent is positive and no larger than the payment. It can never take outstanding to 0 or below.
- `issue-last` fires when payment >= outstanding. It sends exactly the remaining outstanding, which is positive and at most the payment. It then closes the loan, so the total equals the principal and the count is issued+1. No further instalments follow, because the stage is closed.
- Instalments are numbered from one, and the closing count equals the number of instalments sent.

The search verdicts are 'no violation within scope', not proofs. The two queue-prefix claims are vacuous.
