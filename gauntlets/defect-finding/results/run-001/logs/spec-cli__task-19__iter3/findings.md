# Findings

Note: `allium-explore` produced no output within my time limits, even at its smallest scope. These findings come from reading the spec and from `--reads-after-writes`, not from a checker counterexample. The two bugs below depend on one assumption. It is that an action's effects read the state as it was at the start of the step, not values written earlier in the same step. `--reads-after-writes` flags 16 effects in `apply` (spec.allium lines 81-109) that read a state written earlier in the same step. If the language lets later effects see earlier writes, these bugs do not occur.

## 1. `whole-amount-allocated` is broken
Guarantee: for every allocation, fees + interest + principal + credit == amount(r).

Under start-of-step reads, `apply` never reduces `left(r)`. `to-fees(r)`, `to-interest(r)` and `to-principal(r)` all read as 0 at the start of the step. So `left(r) := left(r) - to-fees(r)` subtracts 0, and likewise for the other two. `left(r)` stays equal to `amount(r)`, and `to-credit(r) := left(r)` then sets the credit to the full amount.

Steps:
1. Take a Loan with fees-owed = 1, interest-owed = 0 and principal-owed = 0.
2. Take a Repayment of that loan with amount 1.
3. Run `apply(r)`.
4. It sends `allocated(r, l, fees=1, interest=0, principal=0, credit=1)`. The sum is 2, but the amount is 1.

Credit is also held while fees are still owed, so `credit-only-when-clear` can break too. Take fees-owed = 2 and a repayment of 1. The allocation is fees=1, credit=1, and 1 of the principal's 0 is "paid".

## 2. `no-bucket-overpaid` is broken
Guarantee: the total of fees, interest and principal paid to a loan never exceeds what the loan owes.

The final `match` reads `to-fees`, `to-interest` and `to-principal` from the start of the step, where they are 0. So the dues are decremented by 0 and `fees-due`, `interest-due` and `principal-due` never go down.

Steps:
1. Take a Loan with fees-owed = 1, interest-owed = 0 and principal-owed = 0.
2. Take two Repayments r1 and r2 of that loan, each with amount 1.
3. Run `apply(r1)`, then `apply(r2)`.
4. Both allocations have fees=1, so fees-paid is 2. That is more than fees-owed, which is 1.

`in-order` can also break. The second repayment is allocated as if no fees had been paid yet.
