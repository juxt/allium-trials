# Findings

The checker (`allium-explore`) did not finish within the time I gave it, so I have no ledger verdict. This finding comes from reading the spec, not from a checker run.

## Bug: `fees-due` is never reduced, so fees can be overpaid (`no-bucket-overpaid`)

**Guarantee broken:** `Servicing.no-bucket-overpaid`. Fees paid on a loan must not exceed `fees-owed(l)`. The same fault also breaks `in-order` and `credit-only-when-clear`.

**Cause:** In `Servicer.apply`, the final `match` reduces `interest-due` and `principal-due` by what was allocated. It never reduces `fees-due`. Every repayment on a loan therefore sees the full original fee balance.

**Run** (within the `thorough` scope, Repayment = 2): one loan with `fees-owed = 1`, `interest-owed = 0` and `principal-owed = 0`. Two repayments, r1 and r2, on that loan, each with amount 1.
1. `apply(r1)` sends `allocated(r1, l, fees=1, 0, 0, 0)`. `fees-due(l)` stays at 1.
2. `apply(r2)` sees `fees-due(l) = 1` again and sends `allocated(r2, l, fees=1, 0, 0, 0)`.
3. `fees-paid(allocations, l) = 2 > fees-owed(l) = 1`, so `no-bucket-overpaid` is violated.

**Related effects (my reading, not checked):**
- `credit-only-when-clear`: with fees cleared and nothing else owed, a later repayment is still allocated fees. Money that should become credit is booked as fees instead.
- `in-order`: with `fees-owed = 1` and `interest-owed = 1`, r2 pays another fee and so pays no interest. It is applied against a fee balance that is already cleared.

**Fix:** Add `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` to the final match.
