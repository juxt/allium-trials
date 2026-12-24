# Findings

No bugs found.

Checked with `allium-explore spec.allium --size 2 --numbers 3 --steps 8` (2 loans, 2 repayments, amounts and owed values up to 3, runs up to 8 steps). Every guarantee of `Servicing` (applied-once, whole-amount-allocated, no-bucket-overpaid, in-order, credit-only-when-clear) came back "no violation within" scope, for both the contract on `Book` and on `Servicer`. The search exhausted the reachable states in fewer than 8 steps.

These are bounded results, not proofs. The proof search left obligations open. The spec's own `fast` scope (`--scope fast`) also completed, with no violation on any claim.

I also read the `apply` action by hand. Each step reads the values written by the step before it, and the `--reads-after-writes` listing shows those dependencies. On that reading:
- The fees, interest and principal splits are each capped by what is left of the repayment and by what is still due.
- Credit is only the remainder after principal is fully cleared.
- Each repayment is applied once, because of the `applied` flag.
- The final due-update guard always holds, so the due balances are always reduced.

I found no run that breaks a guarantee.
