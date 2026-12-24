# Findings

Checker status: `allium-explore spec.allium` did not finish within the time I gave it (default scope, and a narrowed
scope of Repayment=2, Loan=1, 4 steps). I have no ledger verdict for any claim. The bug below comes from reading the
spec and tracing it by hand. It assumes the effects in `apply` run in order, each reading the writes before it. The
action's own logic relies on that.

## Bug 1: `left(l)` is never reset, so earlier credit is counted again (breaks `whole-amount-allocated`)

Guarantee: `whole-amount-allocated`: every allocation has fees + interest + principal + credit == amount(x.r).

Cause: `left(loan)` is per-loan state that starts at 0. `apply` does `left += amount(r)`, subtracts the fees, interest
and principal portions, then sets `to-credit(r) := left(loan(r))`. It never zeroes `left` afterwards, so any credit
stays in `left`. The next repayment on the same loan starts from that leftover.

Run (one Loan with fees-owed = 0, interest-owed = 0, principal-owed = 1; two Repayments r1 and r2 on it, each with
amount 1):
1. apply(r1): left = 1. fees-due 0 and interest-due 0 take nothing. principal-due 1 takes 1, so left = 0.
   Allocation is (0, 0, 1, credit 0). That is correct.
2. apply(r2): left = 0 + 1 = 1. All dues are now 0, so to-fees = to-interest = to-principal = 0 and left stays 1.
   to-credit = 1. Allocation is (0, 0, 0, credit 1). That is correct too.
3. Now a third repayment of amount 1 would give left = 2, so credit = 2 against an amount of 1. With
   Repayment size 2 the bug shows another way. Take principal-owed = 0 and both repayments of amount 1. apply(r1)
   gives credit 1 and leaves left = 1. apply(r2) gives left = 2 and credit = 2. The sum 0 + 0 + 0 + 2 is not
   amount(r2) = 1, so the guarantee is broken.

Minimal run: Loan with all three owed amounts 0. Repayments r1 and r2 on it, each of amount 1. Run apply(r1), then
apply(r2). r2's allocation has credit 2 and an amount of 1.

The same leftover also over-allocates credit to a later repayment that is only partly applied to the buckets. The fix
is to reset `left(loan(r)) := 0` after `to-credit(r)` is set. Better, make `left` local to the step.
