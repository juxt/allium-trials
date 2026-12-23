# Findings

## 1. Credit carried in `left(l)` is re-allocated on the next repayment, which breaks `whole-amount-allocated`

**Guarantee broken:** `whole-amount-allocated`. For every allocation x, `fees + interest + principal + credit == amount(x.r)`.

**Cause:** `Servicer.apply` starts with `left(loan(r)) := left(loan(r)) + amount(r)`. `left` is per loan, and it is never reset. After a repayment, `left` still holds the credit from that repayment, because `to-credit(r) := left(loan(r))` copies it without clearing it. The next repayment on the same loan therefore starts from `old credit + amount`. All three buckets are already cleared at that point, so the whole of that sum becomes `to-credit`. The emitted credit is too high by the earlier credit.

**Trace:**
1. Take a loan L with fees-owed 0, interest-owed 0 and principal-owed 1.
2. Repayment r1 on L has amount 2.
   - `left` goes from 0 to 2.
   - `to-fees` is 0 and `to-interest` is 0.
   - `to-principal` is 1, so `left` becomes 1.
   - `to-credit` is 1.
   - Sent: `allocated(r1, L, 0, 0, 1, 1)`. This is consistent, since 0+0+1+1 = 2.
3. Repayment r2 on L has amount 1.
   - `left` goes from 1 to 2.
   - All dues are 0, so `to-fees`, `to-interest` and `to-principal` are all 0.
   - `to-credit` is 2.
   - Sent: `allocated(r2, L, 0, 0, 0, 2)`.
   - The sum is 2, but `amount(r2)` is 1, so the guarantee is violated.

The credit from r1 is counted twice. It is in r1's allocation and again in r2's. The loan now shows more credit than the borrower ever paid.

**Fix direction:** Make `left` local to each repayment. Initialise it to `amount(r)` instead of accumulating it. Keep any cumulative credit in a separate state.
