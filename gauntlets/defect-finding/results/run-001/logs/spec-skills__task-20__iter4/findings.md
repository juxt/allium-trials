# Findings

Tool status: `allium-explore` did not finish within my time limits. The default, `--scope fast` and a reduced `--size`/`--steps` run all printed nothing, and the `--scope thorough` run was stopped at the time limit. The finding below comes from reading the spec and is not a checker verdict.

## 1. `whole-amount-allocated` breaks: leftover credit is counted again on the next repayment

Guarantee: `whole-amount-allocated`. Each allocation must satisfy fees + interest + principal + credit == amount(r).

Cause: `Servicer.apply` starts with `left(loan) := left(loan) + amount(r)`. At the end it sets `to-credit(r) := left(loan(r))` and never resets `left`. So a credit that was already held stays in `left`. The next repayment on the same loan adds its amount to that old credit, and the whole sum is reported as the new credit.

Run (one Loan, two Repayments, numbers up to 2):
1. Loan L has fees-owed 0, interest-owed 0 and principal-owed 1.
2. Repayment r1 has amount 2. `apply(r1)` gives left = 2. It allocates principal 1 and leaves left = 1. It sends `allocated(r1, L, 0, 0, 1, 1)`, which sums to 2 = amount. This one is correct.
3. Repayment r2 has amount 1. `apply(r2)` gives left = 1 + 1 = 2. Nothing is owed, so to-fees = to-interest = to-principal = 0, and to-credit = 2. It sends `allocated(r2, L, 0, 0, 0, 2)`.
4. The sum is 2, but amount(r2) = 1. The guarantee fails, because a unit of credit is allocated twice.

The same bug means the credit reported for a loan can exceed the money actually paid in. I reviewed the other four guarantees, `applied-once`, `no-bucket-overpaid`, `in-order` and `credit-only-when-clear`. I found no breaking run for them by reading, and I am not reporting any bug there.
