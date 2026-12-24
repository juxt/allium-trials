# Findings

Tool status: `allium-explore` printed no ledger. The runs I started either timed out or returned empty output, and one was killed by me. Both findings below come from reading the spec, not from a counterexample the tool printed.

## 1. `whole-amount-allocated` breaks: leftover credit is counted again on the loan's next repayment

Guarantee broken: `whole-amount-allocated` (`x.fees + x.interest + x.principal + x.credit == amount(x.r)`).

`Servicer.apply` adds the repayment to `left(loan(r))`, a per-loan running balance that is never reset. It ends with `to-credit(r) := left(loan(r))`, so `left` keeps the credit after the apply. The next repayment on the same loan starts from that old credit plus its own amount, and reports all of it as its own credit.

Steps:
1. Take one loan with nothing owed (fees, interest and principal all 0; `Money` is Natural, so 0 is allowed). Take two repayments, R1 and R2, on it, each with amount 1.
2. Apply R1. `left` goes 0 → 1. All three buckets get 0. `to-credit(R1)` = 1, so the allocation is (0, 0, 0, 1), which sums to 1. This is correct.
3. Apply R2. `left` goes 1 → 2. All three buckets get 0. `to-credit(R2)` = 2, so the allocation is (0, 0, 0, 2), which sums to 2. `amount(R2)` is 1, so the guarantee fails.

The same happens with debt. Pay a loan off with a surplus, then make any later repayment, and its credit includes the earlier surplus. The credit is also double counted across the whole history.

Fix: reset or consume `left` at the end of `apply`, for example by setting `left(loan(r)) := 0` after `to-credit` is recorded. Alternatively, drop `left` and use a local value.

## 2. `credit-only-when-clear` holds, but the credit guarantees are about per-allocation credit only

This is not a separate bug. The inflated credit from finding 1 also means that the credits summed across a loan's allocations exceed the money repaid. No guarantee states that directly. `whole-amount-allocated` is the one that fails.
