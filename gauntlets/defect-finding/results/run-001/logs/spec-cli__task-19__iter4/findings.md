# Findings

No bugs found that I am confident of.

I read `spec.allium` by hand and then checked it with `allium-explore`. I found no run in which a stated guarantee fails.

Checked scopes (all five `Servicing` guarantees, for both `Book` and `Servicer`):
- Default scope: 1 loan, 1 repayment, amounts up to 1, 6 steps.
- 1 loan, 2 repayments, numbers up to 2, 4 steps. The explorer reported every reachable state was explored.
- 1 loan, 1 repayment, numbers up to 3, 3 steps.

Every check came back "no violation within scope". The queue-prefix claim was proved, but it was never triggered in these scopes.

Limits: larger scopes (for example 3 repayments or 2 loans, with numbers up to 3 and 8 steps) did not finish within the time limit. I can't rule out a bug that needs a bigger instance. The by-hand reading found none either.
