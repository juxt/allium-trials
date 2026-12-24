# Findings

No bugs found that I am confident of.

`allium-explore spec.allium --scope fast` and `--scope thorough` (Loan 1, Repayment up to 2, Money up to 3) gave
"no violation within" for all ten claims: the five `Servicing` guarantees, and the same five on `servicer`.

- `allocations.received-is-a-prefix-of-sent` came out "proved, assuming, vacuous: never triggered". It covers nothing that happens.
- The `thorough` run was "not clean": it used stored failed-proof results. The `fast` run was clean.
- "No violation within" is a search result, not a proof. Only Loan 1 was searched, so runs with several loans were not covered. I did not run `--no-cache`.
- I also read the spec by hand. The `apply` action allocates fees, then interest, then principal, then credit. It reduces the loan's dues by what it allocated. I found no run that breaks a guarantee.
