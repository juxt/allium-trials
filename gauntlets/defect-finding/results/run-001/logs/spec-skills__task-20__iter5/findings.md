# Findings

Note: I could not get a ledger out of `allium-explore`. Every run I tried (the spec's `fast` and `thorough` scopes, and `--size 1/2 --steps 4`) hit my time limit and printed nothing. The finding below comes from reading the spec. The checker did not confirm it.

## Bug: `left` is never reset, so earlier credit is counted again in later repayments

**Guarantee broken:** `whole-amount-allocated`. For every allocation, fees + interest + principal + credit must equal `amount(x.r)`.

**Cause:** `Servicer.apply` does `left(loan) := left(loan) + amount(r)`. It then subtracts the fees, interest and principal parts. It sets `to-credit(r) := left(loan(r))` but never zeroes `left`. Any credit from an earlier repayment therefore stays in `left`. The next repayment on the same loan adds its own amount to that leftover and reports the sum as its credit.

**Run** (one loan L with fees-owed 0, interest-owed 0, principal-owed 1; two repayments r1 and r2 on L):
1. `amount(r1) = 2`, `amount(r2) = 1`. Apply r1: `left = 2`, `to-fees = 0`, `to-interest = 0`, `to-principal = 1`, so `left = 1` and `to-credit(r1) = 1`. The allocation is (0, 0, 1, 1), which sums to 2. This is fine.
2. Apply r2: `left = 1 + 1 = 2`. Fees, interest and principal are all 0 (principal-due is now 0), so `to-credit(r2) = 2`. The allocation is (0, 0, 0, 2), which sums to 2, but `amount(r2) = 1`.

The guarantee fails: 2 ≠ 1. The same thing happens with a loan that owes nothing (r1 = 1, r2 = 1 gives credit 1, then 2). Credit is invented, so `Servicer` over-reports what the borrower holds. The scopes name two repayments, so this fits.

**Fix:** after computing `to-credit`, set `left(loan(r)) := 0`. A cleaner fix is to use a local remainder rather than a per-loan `left`.

## Checked by reading, no bug found

`applied-once`, `no-bucket-overpaid`, `in-order` and `credit-only-when-clear` look correct. This assumes steps within `apply` take effect in sequence, so later reads see earlier writes. If they don't, `apply` is wrong more widely. I did not test that assumption.
