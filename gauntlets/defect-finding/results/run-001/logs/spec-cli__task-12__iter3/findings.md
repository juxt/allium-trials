# Findings

Note: the checker's default scope (1 Loan, 1 Repayment) shows no violation, because the bug needs two repayments on one loan. With `--size Repayment=2 --size Loan=1 --numbers 1 --steps 4`, `allium-explore` reports `no-bucket-overpaid` (and `servicer.no-bucket-overpaid`) failing in 2 steps. The `in-order` and `credit-only-when-clear` variants below come from reading the spec. The checker found no violation of them at that scope, and I did not confirm them.

## 1. `fees-due` is never reduced, so fees are charged again on every repayment
Guarantees broken: `no-bucket-overpaid`, and with it `in-order` and `credit-only-when-clear`.

In `Servicer.apply`, the closing match reduces `interest-due` and `principal-due` but never `fees-due`. Every repayment on a loan is therefore allocated fees against the full `fees-owed`.

Run: one loan with fees-owed = 1, interest-owed = 0, principal-owed = 0, and two repayments r1 and r2 on that loan, each of amount 1.
1. `apply(r1)` sends allocated(r1, l, fees 1, interest 0, principal 0, credit 0). `fees-due(l)` stays 1.
2. `apply(r2)` sends allocated(r2, l, fees 1, 0, 0, 0). `fees-due(l)` is still 1.
3. `fees-paid(allocations, l)` is 2, which exceeds `fees-owed(l)` of 1. `no-bucket-overpaid` fails.

Variant that breaks `in-order`: fees-owed = 1, interest-owed = 1, and two repayments of amount 2. The second one pays fees 1 again, then interest 1. Cumulative fees paid is 2, not 1, so `fees-paid(before x) + x.fees == fees-owed` fails for an allocation with interest > 0.

Variant that breaks `credit-only-when-clear`: the second repayment sends money to fees that should have gone to later buckets or to credit. Fee payments are no longer bounded by what is owed. The credit-versus-principal accounting can therefore be wrong, because money is counted against fees twice.

Fix: also set `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` in the closing match.
