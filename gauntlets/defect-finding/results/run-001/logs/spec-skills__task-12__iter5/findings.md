# Findings

Checked with `allium-explore spec.allium --size Repayment=2 --size Loan=1 --numbers 2 --steps 4 --no-cache`.
The default scope (1 Loan, 1 Repayment) shows "no violation within" for every claim. It cannot reach this bug, because the bug needs two repayments on one loan.

## Bug: the fees balance is never reduced, so fees are charged again on every later repayment

`Servicer.apply` (spec.allium, lines 102-108) reduces `interest-due` and `principal-due` after an allocation. It never reduces `fees-due(loan(r))`. Every later repayment on the same loan is therefore again allocated up to the full original fees.

Guarantees broken (checker verdicts):
- `no-bucket-overpaid`: fails (2 steps). The `servicer.` copy of the claim also fails (2 steps).
- `in-order`: fails (2 steps). The `servicer.` copy of the claim also fails (2 steps).

### Run
1. Loan L has fees-owed = 1. Repayments r1 and r2 are both on L, each with amount 1. The interest and principal owed can be any value.
2. `apply(r1)` allocates fees = 1 and sends `allocated(r1, L, 1, 0, 0, 0)`. fees-due(L) stays 1.
3. `apply(r2)` sees fees-due(L) = 1 and allocates fees = 1 again. It sends `allocated(r2, L, 1, 0, 0, 0)`.
4. fees-paid(L) = 2, which is more than fees-owed(L) = 1. This breaks `no-bucket-overpaid`.

For `in-order`, take interest-owed ≥ 1 and make r2's amount 2, so r2 allocates fees = 1 and interest = 1. For r2, fees-paid before it (1) plus x.fees (1) = 2, which is not fees-owed (1). Interest is therefore paid while the fee check fails.

Fix: add `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` in the `true` arm of the final match.

## Not found
`applied-once`, `whole-amount-allocated` and `credit-only-when-clear` show "no violation within" in this scope. This is a bounded search, not a proof.
