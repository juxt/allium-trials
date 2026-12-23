# Findings

## 1. Interest is allocated before fees, breaking `in-order`

**Guarantee broken:** `in-order`. Interest is paid only once the fees are cleared.

**Cause:** In `Servicer.apply` (spec.allium, lines 77-100), the steps run in the order interest, fees, principal. The header says fees, then interest, then principal. Interest takes its share of `left(r)` first. Fees get only what remains.

**Run:**
1. Loan L has fees-owed = 1, interest-owed = 1 and principal-owed = 0.
2. Repayment R has loan L and amount 1.
3. `apply(R)` runs. `left` = 1 >= interest-due = 1, so to-interest = 1 and left becomes 0. Fees then get to-fees = 0.
4. The queue receives `allocated(R, L, fees=0, interest=1, principal=0, credit=0)`.
5. For this allocation x, x.interest > 0. The guarantee needs fees-paid(before x) + x.fees == fees-owed(L), which is 0 + 0 == 1. That is false.

Interest is paid while fees are still owed. `whole-amount-allocated` and `no-bucket-overpaid` still hold in this run. Only the ordering is wrong.

**Fix:** Compute and deduct fees first, then interest, then principal.

I read the spec by hand. I started `allium-explore spec.allium`, but it hit the 120s timeout and I did not wait for its ledger. This finding rests on the trace above.
