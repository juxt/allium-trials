# Findings

## Bug 1: `apply` pays interest before fees (breaks `in-order`)

Guarantee broken: `Servicing.in-order`. Interest may be paid only once fees are cleared.

In `Servicer.apply`, the steps run in this order: `to-interest` is computed first from `left(r)`, and `left` is reduced. Then `to-fees` is computed from what remains. Then `to-principal`. The spec's header says fees come first, then interest, then principal. The implementation swaps fees and interest.

Run:
1. Loan `L` with fees-owed = 1, interest-owed = 1, principal-owed = 0.
2. Repayment `R` on `L` with amount 1.
3. Fire `apply(R)`.
   - `left(R)` = 1 >= interest-due = 1, so `to-interest` = 1 and `left` = 0.
   - Then `to-fees` = `left` = 0.
   - The servicer sends `allocated(R, L, fees=0, interest=1, principal=0, credit=0)`.
4. For this allocation `x.interest > 0`, but `fees-paid(before x) + x.fees` = 0, which is not `fees-owed(L)` = 1. `in-order` fails.

Fix: compute `to-fees` first, then `to-interest`, then `to-principal`.

Status: confirmed by `allium-explore` at the default scope. `in-order` (and `servicer.in-order`) fail in 1 step. The other claims show no violation within that scope.
