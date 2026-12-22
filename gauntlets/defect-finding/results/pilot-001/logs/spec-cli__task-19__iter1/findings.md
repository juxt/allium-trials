# Findings

No bugs found that I am confident of.

- `allium-explore spec.allium --steps 8` (up to 2 Loans, 2 Repayments, numbers up to 1) reported no violation for all five guarantees (`applied-once`, `whole-amount-allocated`, `no-bucket-overpaid`, `in-order`, `credit-only-when-clear`), on both `Book` and `Servicer`. The search covered every reachable state in that scope. No proof for every size was obtained.
- I read `Servicer.apply` by hand and found no run that breaks a guarantee. Each bucket takes min(left, due), and `left` shrinks by what was taken. Credit is whatever is left after principal. Dues shrink by exactly what was allocated, and `applied` stops a repayment being applied twice.
- Wider scopes (numbers 2 or 3, 2 Repayments) timed out before reporting. They are unchecked, so the result holds only for the scope above.
