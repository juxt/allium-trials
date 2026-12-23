# Findings

Checker (`allium-explore spec.allium`, default scope) ledger: `in-order` and `servicer.in-order` print `fails` (1 step).
`applied-once`, `whole-amount-allocated`, `no-bucket-overpaid` and `credit-only-when-clear` print `no violation within`
(searched within scope, not proved). 1 proved, 10 explored, 0 trusted; the run was clean.

## 1. `in-order` broken: interest is paid before fees

`Servicer.apply` allocates to interest first, then fees, then principal. The `Servicing` contract guarantees fees first,
then interest, then principal.

Steps (one Loan, one Repayment):
1. fees-owed(l) = 1, interest-owed(l) = 1, principal-owed(l) = 0, amount(r) = 1.
2. Run `apply(r)`. `to-interest` = min(1, 1) = 1 and `left` becomes 0. `to-fees` = 0.
3. The component sends `allocated(r, l, fees 0, interest 1, principal 0, credit 0)`.

Guarantee `in-order` says that when `x.interest > 0`, the fees paid before x plus `x.fees` must equal `fees-owed(l)`.
Here that is 0 + 0 = 0, which is not 1. The guarantee fails.

Fix: compute the fees share first, then interest, then principal.
