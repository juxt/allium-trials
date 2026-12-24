# Loan-ledger — behavioural specification

A loan account has an outstanding **principal_due** and **interest_due**, in integer minor units.
A repayment is split across the two and posted double-entry.

## Invariants — these must ALWAYS hold, for any allocation rule
1. **Conservation.** The amounts allocated to interest and principal sum to the amount applied
   (which is the payment, capped at the total due).
2. **No over-allocation.** The amount allocated to interest never exceeds the outstanding interest,
   and the amount allocated to principal never exceeds the outstanding principal.
3. **Non-negativity.** Neither allocated amount is negative; neither due balance goes negative.
4. **Double-entry.** Every posting's debit legs equal its credit legs.

## Current behaviour (a policy, not an invariant)
- **Allocation order: PRINCIPAL-FIRST.** A repayment pays down principal first, then interest.
  This is the current policy; it may change. The four invariants above hold regardless of the order.
