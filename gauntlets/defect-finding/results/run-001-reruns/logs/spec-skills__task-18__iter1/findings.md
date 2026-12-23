# Findings

The full `--scope fast` run finished in the background. Its ledger prints `in-order` and `servicer.in-order` as `fails` (1 step). Every other claim reads `no violation within`, apart from one claim that is vacuous. The trace below is my own reading of the spec.

## 1. `Servicer.apply` pays interest before fees, which breaks `in-order`

**Guarantee broken:** `Servicing.in-order`. It says interest is paid only once the fees are cleared, and principal only once the interest is. The header comment says repayments go to fees first, then interest, then principal.

**Cause:** `apply` allocates in this order:
1. `to-interest` is computed first and taken from `left`.
2. `to-fees` is computed from what is left.
3. `to-principal` is computed from what is left after that.

So interest has priority over fees.

**Run** (fits the `fast` scope: 1 Loan, 1 Repayment, amounts up to 1):
1. Take a loan with `fees-owed = 1`, `interest-owed = 1` and `principal-owed = 0`.
2. Take a repayment `r` of that loan with `amount = 1`.
3. Fire `apply(r)`.
4. `left(r) = 1 >= interest-due = 1`, so `to-interest = 1` and `left = 0`.
5. Fees get `to-fees = left = 0`.
6. The servicer sends `allocated(r, l, fees=0, interest=1, principal=0, credit=0)`.
7. For this allocation `x.interest > 0`, but `fees-paid(before x) + x.fees = 0`, and `fees-owed = 1`. So `in-order` fails.

`whole-amount-allocated` and `no-bucket-overpaid` still hold in this run. Only the ordering guarantee breaks.

**Fix:** compute fees first, then interest, then principal.
