# Findings

## 1. Credit is carried in `left` and counted again by the next repayment (breaks `whole-amount-allocated`)

Guarantee broken: every allocation satisfies `fees + interest + principal + credit == amount(r)`.

`Servicer.apply` starts with `left(l) := left(l) + amount(r)`. It never resets `left`. After
the buckets are filled, `to-credit(r) := left(l)` and `left(l)` keeps that value. The next
repayment on the same loan therefore starts from the old credit plus its own amount, and
reports all of it as its own `credit`.

Steps:
1. Take a loan with `fees-owed = interest-owed = principal-owed = 0`. Any loan whose buckets are already fully paid behaves the same way.
2. Repayment r1 on the loan has amount 1. `apply(r1)` sets `left = 1`, allocates 0 to every bucket, and sends `allocated(r1, l, 0, 0, 0, 1)`. This is fine.
3. Repayment r2 on the same loan has amount 1. `apply(r2)` sets `left = 1 + 1 = 2`, allocates 0 to every bucket, and sends `allocated(r2, l, 0, 0, 0, 2)`.
4. That event has `0 + 0 + 0 + 2 != amount(r2) = 1`. The guarantee fails, and total credit across the loan's history is 3 for 2 units paid.

I found this by reading the code. I did not run it. The explorer's default scope has only one
Repayment, and every run with two Repayments hit the time cap before returning a ledger.

The same leftover also breaks `credit-only-when-clear` less obviously. Credit left over from an
earlier repayment is re-applied to later buckets as if it were new money.

## Not confirmed

`allium-explore` at its default scope (1 Loan, 1 Repayment, numbers up to 1, 6 steps) reported
`in-order` (and `servicer.in-order`) as failing in 1 step. I could not retrieve the
counterexample trace, because the runs I started with output captured never finished. I am not
reporting it as a confident bug.
