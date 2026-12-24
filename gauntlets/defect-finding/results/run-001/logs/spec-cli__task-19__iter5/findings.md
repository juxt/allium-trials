# Findings

No bugs found that I am confident of.

The checker (`allium-explore`) did not finish. Every run timed out or was killed, at default scope and at smaller scopes, and none produced a ledger. This review therefore rests on reading the spec by hand, not on a checker verdict.

I traced `Servicer.apply` against each guarantee, treating the steps as sequential. Each of these held:
- **applied-once:** `applied(r)` gates the action.
- **whole-amount-allocated:** `left` starts at `amount(r)`, each bucket takes `min(left, due)`, and the remainder becomes the credit.
- **no-bucket-overpaid:** each share is at most the bucket's `due`, and `due` is reduced by that share. The final guard is therefore always true.
- **in-order:** a bucket gets a positive share only when the earlier buckets were fully paid. If the repayment runs out, `left` is 0 and later shares are 0.
- **credit-only-when-clear:** credit is positive only when the principal share equals `principal-due`, which means principal is fully paid.
