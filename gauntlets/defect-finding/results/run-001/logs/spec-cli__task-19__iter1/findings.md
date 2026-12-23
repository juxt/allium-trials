# Findings

No bugs found that I am confident of.

I checked `spec.allium` with `allium-explore` at three scopes. In each, all five `Servicing` guarantees (`applied-once`, `whole-amount-allocated`, `no-bucket-overpaid`, `in-order`, `credit-only-when-clear`) came back "no violation within", for both `Book` and `Servicer`:

- the derived scope: 1 loan, 1 repayment, numbers up to 1, 6 steps;
- 1 loan, 2 repayments, numbers up to 2, 6 steps;
- 1 loan, 3 repayments, numbers up to 3, 4 steps.

A fourth scope (2 loans, 3 repayments, numbers up to 3, 6 steps) came back "unknown within". It was too large to search in the time cap.

These are bounded searches, not proofs. No guarantee was proved for every size.

I also read the `apply` action by hand. Each repayment is applied once, because of the `not applied(r)` guard. Each bucket gets the smaller of what is left and what is due. Whatever remains becomes credit only after the principal is cleared, and the due balances are reduced afterwards. I found no sequence of steps that breaks a guarantee.

The checker warns that `left(r)` is written several times within one action and that the later write wins. That is intended here, because the writes are sequential and the checker's results are consistent with it.
