# Findings

## Bug 1: `fees-due` is never reduced, so fees can be charged repeatedly (breaks `no-bucket-overpaid`; also `in-order`)

In `Servicer.apply`, the final `match` reduces `interest-due` and `principal-due` for the loan. It never reduces `fees-due`. The fee balance therefore stays at `fees-owed(l)` after fees have been paid.

Steps:
1. Take one loan L with `fees-owed(L) = 1`. Create two repayments R1 and R2 on L, each with amount 1.
2. Run `apply(R1)`. It sends `allocated(R1, L, fees=1, interest=0, principal=0, credit=0)`. `fees-due(L)` stays 1.
3. Run `apply(R2)`. `fees-due(L)` is still 1, so it sends `allocated(R2, L, fees=1, ...)`.
4. `fees-paid(allocations, L) = 2 > fees-owed(L) = 1`, so `no-bucket-overpaid` fails.

Consequences:
- Money is also misallocated: R2 should have gone to interest, principal or credit.
- The same fault can break `in-order`. With `fees-owed = 1` and `interest-owed = 1`, R1 pays 1 fee. R2 pays 1 fee again and none to interest. A later R3 of amount 1 pays interest, but the fee total before it is 2, which is not equal to `fees-owed`, so `in-order` fails.

Fix: in the final `match`, also set `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)`.

I found this by reading the spec. The `allium-explore` runs I tried did not return output within the time limit, so I did not confirm it with the checker.
