# Findings

No bugs found that I am confident of.

`allium-explore spec.allium` returned "no violation within" for all ten claims at both scopes I ran. These are searches within a scope, not proofs. The scopes were:
- the default scope: 1 Loan, 1 Repayment, numbers up to 1, 6 steps;
- a wider one: 1 Loan, 2 Repayments, numbers up to 2, 4 steps.

The one proved claim, `allocations.received-is-a-prefix-of-sent`, is vacuous (never triggered). It rests on the declared simplification that the queue is unbounded.

Not checked:
- Multiple loans, longer runs, and larger amounts were not explored.
- `--reads-after-writes` flags many reads of values written earlier in the same `apply` step. The search treated these as sequential and found nothing. If the real semantics were old-state reads, whole-amount-allocated would break. I could not confirm that, so it is not reported as a bug.
