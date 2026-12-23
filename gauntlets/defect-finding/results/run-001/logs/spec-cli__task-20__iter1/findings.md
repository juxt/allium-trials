# Findings

## Bug 1: `whole-amount-allocated` broken — credit is double-counted on later repayments

**Guarantee:** every allocation satisfies `fees + interest + principal + credit == amount(r)`.

**Cause:** `Servicer.apply` starts with `left(loan(r)) := left(loan(r)) + amount(r)`. `left` is per-loan state and is never reset. The last step stores `to-credit(r) := left(loan(r))` but doesn't clear `left`. Any credit already held on the loan is therefore added into the next repayment's pool. It is then allocated again, and re-reported as credit.

**Run:**
1. Take one Loan with fees-owed = 0, interest-owed = 0 and principal-owed = 1. Take two Repayments r1 (amount 2) and r2 (amount 1) on that loan.
2. `apply(r1)`: left = 2. to-fees = 0, to-interest = 0, to-principal = 1, so left = 1. to-credit = 1. The allocation is (0, 0, 1, 1), which sums to 2, so it holds.
3. `apply(r2)`: left = 1 + 1 = 2. to-fees = 0, to-interest = 0, to-principal = 0 (principal-due is now 0). to-credit = 2. The allocation is (0, 0, 0, 2), which sums to 2, but amount(r2) = 1. The guarantee fails.

The same happens with all three owed amounts at 0. r1 of amount 1 gives credit 1, and r2 of amount 1 gives credit 2.

I did not confirm this with `allium-explore`. Its searches timed out in this environment with no output. The finding comes from tracing the spec by hand.
