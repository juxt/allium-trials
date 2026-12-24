# Findings

## 1. `in-order` broken: interest is allocated before fees

Guarantee broken: `Servicing.in-order` ("Interest is paid only once the fees are cleared, and principal only once the interest is").

Cause: in `Servicer.apply`, the first `match` allocates `to-interest` from `left(r)` before fees are considered. Fees only get what remains afterwards. The order is interest, then fees, then principal, but the spec says fees, then interest, then principal.

Run (one Loan with fees-owed = 1, interest-owed = 1, principal-owed = 0; one Repayment of amount 1):
1. `apply(r)`: `left(r)` = 1 >= `interest-due` = 1, so `to-interest` = 1 and `left` = 0.
2. Fees: `left` = 0 < `fees-due` = 1, so `to-fees` = 0.
3. `allocations.send(allocated(r, l, fees 0, interest 1, principal 0, credit 0))`.

The allocation has `interest > 0`, but `fees-paid(before) + fees` = 0, which is not `fees-owed` = 1. So `in-order` fails.

Status: found by reading the spec. I started `allium-explore` but it had not finished when I wrote this, so I have no checker output for it.

## Checker result

`allium-explore spec.allium` (default scope) reports `in-order` and `servicer.in-order` as **fails**, each with a counterexample of 1 step. The other four claims (`applied-once`, `whole-amount-allocated`, `no-bucket-overpaid`, `credit-only-when-clear`) report "no violation within" the default scope. That scope is small, so it is not a proof.
