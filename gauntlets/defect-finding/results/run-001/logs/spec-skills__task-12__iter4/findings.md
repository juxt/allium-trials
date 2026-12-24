# Findings

## Bug: `fees-due` is never reduced, so fees are charged again on every later repayment

`Servicer.apply` reduces `interest-due` and `principal-due` after allocating. It never reduces `fees-due(loan(r))`.
The second `Servicer` state mutation is missing: there is no `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)`.

**Guarantees broken:** `no-bucket-overpaid` and `in-order`. Both fail in the `Servicing` contract and in `servicer.*`.

**Run (the checker found it in 2 steps):**
- Take one loan `l` with `fees-owed = 1`. Give it two repayments, `r1` and `r2`, each with amount 1. The scope needed is 1 Loan, 2 Repayment, numbers up to 2.
- Step 1: `apply(r1)` allocates fees 1, interest 0, principal 0, credit 0. `fees-due(l)` stays at 1.
- Step 2: `apply(r2)` sees `fees-due(l) = 1` again and allocates another fee of 1.
- `fees-paid(l) = 2 > fees-owed(l) = 1`, which breaks `no-bucket-overpaid`.
- The same pair of steps breaks `in-order`. If `interest-owed` is 1 and `fees-owed` is 1, `r2` gets fees 1 again. Interest stays unpaid, although the fees were already cleared by `r1`.

The default derived scope (1 Repayment) does not reach this. The ledger there reports "no violation within", which is misleading. Run it with `allium-explore spec.allium --size Loan=1 --size Repayment=2 --numbers 2`.

The other guarantees (`applied-once`, `whole-amount-allocated`, `credit-only-when-clear`) showed no violation in that scope. I report no other bugs.
