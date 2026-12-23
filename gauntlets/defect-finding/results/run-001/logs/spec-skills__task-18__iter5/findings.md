# Findings

Status: the checker ran to completion in the background (`allium-explore spec.allium`, default scope). Ledger verdicts:

- `in-order`: **fails (1 steps)**. `servicer.in-order`: **fails (1 steps)**.
- `applied-once`, `whole-amount-allocated`, `no-bucket-overpaid`, `credit-only-when-clear` (and the `servicer.` copies): no violation within the scope. That is not a proof.
- `allocations.received-is-a-prefix-of-sent`: proved, assuming, vacuous: never triggered.

The ledger counts 0 cells proved for every size. This was a default-scope run, so those verdicts hold only within that scope.

## Bug 1: `apply` pays interest before fees, which breaks `in-order`

**Guarantee broken:** `Servicing.in-order`. The header comment says repayments go to fees first, then interest, then principal. The guarantee says an allocation with `interest > 0` needs the fees to be cleared.

**Cause:** In `Servicer.apply`, the interest block (`to-interest`, lines 77-84) runs before the fees block (`to-fees`, lines 85-92). Interest therefore takes `left` first, and fees get only what remains.

**Run:**
1. Take a Loan with `fees-owed = 1`, `interest-owed = 1` and `principal-owed = 0` (or 1). Take a Repayment `r` on it with `amount = 1`, which satisfies the `> 0` filter.
2. Run `Servicer.apply(r)`.
3. `left = 1 >= interest-due = 1`, so `to-interest = 1` and `left = 0`.
4. `left = 0 >= fees-due = 1` is false, so `to-fees = 0`.
5. The step sends `allocated(r, loan, fees 0, interest 1, principal 0, credit 0)`.
6. For this allocation `x.interest > 0`, but `fees-paid(take-before(x)) + x.fees = 0 != fees-owed = 1`. `in-order` is violated after a single step.

`whole-amount-allocated` and `no-bucket-overpaid` still hold in this run.

**Fix:** Move the fees block above the interest block.
