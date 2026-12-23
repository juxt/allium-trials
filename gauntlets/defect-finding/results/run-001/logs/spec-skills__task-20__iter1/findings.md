# Findings

Found by reading the spec. I could not get a verdict ledger for this spec from `allium-explore`. It did not finish in time at any scope I tried (`--scope fast`, and sizes 1–2 with 3–8 steps). Bug 1 rests on tracing the `apply` action by hand, not on a checker counterexample.

## Bug 1: credit is carried over and counted again by the next repayment on the same loan
**Guarantee broken:** `whole-amount-allocated`. Every unit of a repayment lands in exactly one place, so fees + interest + principal + credit == amount(r).

**Cause:** `left(l)` is working state and is never reset. After a repayment, `left(loan(r))` still holds that repayment's credit. The next `apply` on the same loan starts with `left := left + amount(r)`, so the old credit is added to the new amount. The final `to-credit(r) := left(loan(r))` then reports old credit + new leftover.

**Run:**
1. Take one Loan `l` with fees-owed = interest-owed = principal-owed = 0. Take two Repayments `r1` and `r2` on `l`, each with amount 1.
2. `apply(r1)`: `left` = 0 + 1 = 1. Nothing is due, so every bucket gets 0 and `to-credit(r1)` = 1. The sum is 1 = amount, which is fine. `left(l)` stays 1.
3. `apply(r2)`: `left` = 1 + 1 = 2. Every bucket gets 0 and `to-credit(r2)` = 2.
4. The event `allocated(r2, l, 0, 0, 0, 2)` sums to 2, but `amount(r2)` = 1, so the guarantee fails.

The same happens on any loan that is fully cleared by one repayment with a surplus. A later repayment on that loan is then reported with extra credit.

**Knock-on effect:** `credit-only-when-clear` still holds in this run. The credit reported across the loan's allocations overstates the money actually received, because the same surplus is counted twice.
