# Findings

No bugs found in `spec.allium`.

I traced each guarantee of `Servicing` against the `Servicer.apply` action:

- **applied-once**: `apply` requires `not applied(r)` and sets `applied(r)` in the same action, so there is at most one allocation per repayment.
- **whole-amount-allocated**: each bucket takes `min(left, due)` and `left` is reduced by that amount. The remainder becomes `to-credit`, so the four parts sum to `amount(r)`.
- **no-bucket-overpaid**: each bucket's due is reduced by exactly what was allocated, and `to-x <= x-due`. Cumulative payments therefore never exceed the owed amounts. The guard in the final `match` is always true.
- **in-order**: interest is positive only if `left` was positive after fees, which means fees-due was fully paid. The same argument holds for principal after interest.
- **credit-only-when-clear**: credit is positive only if `left` was positive after principal, which means principal-due was fully paid.
