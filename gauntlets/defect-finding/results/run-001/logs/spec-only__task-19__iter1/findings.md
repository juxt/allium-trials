# Findings

No bugs found that I am confident of.

I traced each guarantee in `Servicing` against the `Servicer.apply` action: applied-once, whole-amount-allocated, no-bucket-overpaid, in-order and credit-only-when-clear. In each case I looked for a run that breaks it.

- **applied-once:** `apply` requires `not applied(r)` and sets `applied(r) := true` in the same step, so a repayment can be allocated at most once.
- **whole-amount-allocated:** each bucket takes `min(left, due)` and `left` is reduced by that amount. The remainder goes to `to-credit`, so the four parts always sum to `amount(r)`.
- **no-bucket-overpaid:** each bucket is capped at its remaining due. The due amounts are reduced by exactly what was allocated, per loan. The final guard in `apply` is always true, so the reduction always happens.
- **in-order:** interest is non-zero only if `left` still has funds after the fees step. That happens only when the fees were fully covered, meaning the fees due were cleared. The same argument applies from interest to principal.
- **credit-only-when-clear:** credit is non-zero only if `left` is still positive after the principal step. At that point the principal due, and so the fees and interest due, are all zero. The guarantee as written only checks principal, so it is weaker than its comment says. No run of the implementation violates it.
