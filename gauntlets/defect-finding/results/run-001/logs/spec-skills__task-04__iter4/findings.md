# Findings

## Bug: fees-within-cap broken, because the fee is fixed at `quote` from `used`, which only changes at `settle`

Guarantee broken: `fees-within-cap` (`Account |> all(a -> fees-paid(fees, a) <= cap(a))`). The same claim fails as `production.fees-within-cap`.

`allium-explore spec.allium --scope thorough --no-cache` printed "fails (4 steps)" for both claims.

Steps (one account `a`, two payments `p1` and `p2` from `a`; for example cap 1, domestic-fee 1, and both payments in the account's currency):
1. `quote(p1)`: used(a) = 0, so the remaining cap is 1 and fee(p1) = 1.
2. `quote(p2)`: used(a) is still 0, because `used` only changes in `settle`, so fee(p2) = 1.
3. `settle(p1)`: sends a fee of 1 and sets used(a) = 1.
4. `settle(p2)`: sends a fee of 1 with no recheck against `used`. The total fee is 2, which is more than cap 1.

Cause: the remaining cap is computed at quote time and not re-evaluated at settle time. A fix is to compute the fee in `settle`, or to reserve the fee against `used` when quoting.

## Other claims

`one-fee-per-payment`, `domestic-pays-at-most-domestic-fee`, `foreign-pays-at-most-foreign-fee` and `debit-is-cost-and-fee` (and their `production.` copies) read "no violation within" the scope: up to 2 Currency, 1 Account, 2 Payment, numbers up to 3, 12 steps. They are not proved. I report no bug for them.
