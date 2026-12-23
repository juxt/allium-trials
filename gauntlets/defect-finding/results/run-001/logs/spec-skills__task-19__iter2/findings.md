# Findings

No bugs found that I am confident of.

`allium-explore spec.allium` was run at three scopes. All used `--libraries`-free runs, because the spec imports nothing and there is no `libraries/` directory.

- Default scope: 1 Loan, 1 Repayment, numbers up to 1, 6 steps.
- 1 Loan, 2 Repayments, numbers up to 2, 6 steps.
- `--scope thorough --numbers 3 --steps 8`: 1 Loan, 2 Repayments, numbers up to 3, 8 steps.

In every run, all ten Servicing claims (`applied-once`, `whole-amount-allocated`, `no-bucket-overpaid`, `in-order`, `credit-only-when-clear`, each stated on the Book and on the Servicer) read "no violation within". That is a search result within the scope, not a proof.

`allocations.received-is-a-prefix-of-sent` read "proved, assuming, vacuous: never triggered". It covers nothing that happens in these runs, and the proof assumes the unbounded queue.

I also read the `apply` action by hand: the fees, interest and principal waterfall, the credit remainder, and the decrement of the amounts due. I found no run that breaks a guarantee.

Not checked: scopes beyond 1 Loan and 2 Repayments, and runs longer than 8 steps.
