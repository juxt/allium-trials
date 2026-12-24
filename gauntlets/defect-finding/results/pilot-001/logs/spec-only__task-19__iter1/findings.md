# Findings

No bugs found that I am confident of.

I checked each guarantee in `Servicing` against the `Servicer.apply` action:

- **applied-once:** `apply` requires `not applied(r)` and sets `applied(r)` in the same step as the single `send`.
- **whole-amount-allocated:** each bucket takes `min(left, due)` and subtracts that from `left`. The credit is the remainder, so the four parts sum to `amount(r)`.
- **no-bucket-overpaid:** each `to-*` is at most the matching `*-due`, and the due balances are reduced by exactly what was sent. The guard on the final `match` is therefore always true.
- **in-order:** interest is above 0 only if something was left after the fees, which means the fees were fully paid. Principal is above 0 only if the interest was fully paid.
- **credit-only-when-clear:** credit is above 0 only if `left` exceeded `principal-due`. The principal is then fully paid.

I assumed the statements in an action run one after another, so each `match` sees the updates made by the ones before it. I did not treat anything as a bug that depends on a different reading of that.
