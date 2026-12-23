# Findings

## Bug 1: interest is allocated before fees, so `in-order` is broken

**Guarantee broken:** `Servicing.in-order`. Interest may be paid only once fees are cleared.

**Cause:** In `Servicer.apply`, `to-interest` is computed first and deducted from `left(r)`. Only then are fees computed, from whatever is left over. The spec says fees come first, then interest, then principal, but the code applies interest, then fees, then principal.

**Run:**
1. Loan L has fees-owed = 1, interest-owed = 1 and principal-owed = 1.
2. Repayment R has loan L and amount 1.
3. Fire `apply(R)`. `left(R)` = 1 >= interest-due = 1, so to-interest = 1 and left = 0. Then to-fees = left = 0. Then to-principal = 0.
4. The sent allocation is (R, L, fees 0, interest 1, principal 0, credit 0).
5. For this allocation, `x.interest > 0` holds. But fees-paid before it (0) plus x.fees (0) is 0, and that is not equal to fees-owed (1). `in-order` is violated.

Fees are underpaid while interest is overpaid relative to the stated priority. The sizes in the spec's `check` annotations are enough to produce this: 1 Loan, 1 Repayment, and Money up to 2.

**Checker confirmation:** `allium-explore spec.allium` reports `in-order` (and `servicer.in-order`) as failing with a counterexample of 1 step. The other claims show no violation within the derived scope (1 Loan, 1 Repayment, numbers up to 1, 6 steps).
