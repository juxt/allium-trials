# Findings

## 1. `whole-amount-allocated` broken: leftover credit is re-added to the next repayment

Guarantee: for every allocation x, `fees + interest + principal + credit == amount(x.r)`.

Cause: `Servicer.apply` starts with `left(loan) := left(loan) + amount(r)`. After each
apply, `left(loan)` keeps the credit (`to-credit(r) := left(loan(r))`, and it is never reset).
The next repayment on the same loan therefore starts from the old credit plus its own
amount, and that total is what it reports as `credit`.

Steps (one loan with nothing owed, or with owed amounts that the first repayment clears):
1. Loan L: fees-owed = 0, interest-owed = 0, principal-owed = 0.
2. Repayment r1 on L, amount 1. apply(r1): left = 1. Nothing is owed, so to-fees = to-interest = to-principal = 0.
   to-credit(r1) = 1. Sent: allocated(r1, L, 0, 0, 0, 1). This is correct. `left(L)` stays 1.
3. Repayment r2 on L, amount 1. apply(r2): left = 1 + 1 = 2. Sent: allocated(r2, L, 0, 0, 0, 2).
   0+0+0+2 != amount(r2) = 1, so the guarantee fails.

The same thing happens when r1 is larger than the debt. For example, with principal-owed = 1 and
r1 = 3, r1 gets principal 1 and credit 2. A later r2 = 1 then reports credit 3.

Fix: compute the allocation from `amount(r)` alone, as a local value. Keep the credit in a separate
balance (for example `credit-held(l)`) and don't feed it back into `left`.

## Status
I found this by reading the spec. I could not confirm it with `allium-explore`: every run
(default scope and `--scope fast`) hit my timeouts without printing a ledger. The trace above
follows directly from the `apply` action's text.

I found no other bug I'm confident of. The other guarantees (`applied-once`, `no-bucket-overpaid`,
`in-order`, `credit-only-when-clear`) looked correct for a single repayment against a loan.
