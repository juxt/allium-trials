# Findings

No bugs found.

`allium-explore` ran at `--size 2 --numbers 3 --steps 8`: 2 loans, 2 repayments, amounts up to 3. It reported no violation for all five `Servicing` guarantees, both on `Book` and on the `Servicer` itself. The guarantees are applied-once, whole-amount-allocated, no-bucket-overpaid, in-order and credit-only-when-clear. The search reached every reachable state in fewer than 8 steps. This is a search within that scope, not a proof for every size.

I also read the `apply` action by hand and found no violating run. Each bucket takes the minimum of what is left and what is due, in the order fees, interest, principal. The remainder becomes credit only when principal is fully covered. The `applied` flag stops a repayment being allocated twice. The final guard on the due-balance update is always true.

One caveat: the default run and the spec's `fast` scope timed out in my sandbox, so I did not get a verdict from either. The larger run above is the only one that finished.
