# Findings

No bugs found that I am confident of.

I checked each guarantee in `Servicing` against the `Servicer.apply` action. I read the action as running its steps in order, so each assignment is visible to the lines after it.

- **applied-once**: `apply` requires `not applied(r)` and sets `applied(r) := true` in the same step, so a repayment is allocated at most once.
- **whole-amount-allocated**: `left` starts at `amount(r)`. Each bucket takes `min(left, due)` and `left` is reduced by exactly that. `to-credit` is the remainder, so the four parts sum to the amount.
- **no-bucket-overpaid**: each bucket takes at most its remaining `*-due`. The final `match` condition is always true, so the due balances are always reduced by what was allocated. Cumulative payments per loan therefore never exceed `*-owed`.
- **in-order**: interest is above 0 only if the fee step left something over. That happens only when fees were paid in full, which makes the fees paid before plus `x.fees` equal `fees-owed`. Principal follows the same logic for interest. Allocations are sent in the same order as the state updates, so `take-before` agrees with the state.
- **credit-only-when-clear**: credit is above 0 only if the principal step left something over, which means the principal was paid in full.

Caveat: this conclusion depends on sequential reading of `apply`. If assignments were instead read against the pre-state, `to-fees(r)` would read as 0 in the following `left(r)` update, and the allocation would break. The structure of the spec suggests sequential reading is intended.
