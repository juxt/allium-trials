# Findings

Checked with `allium-explore spec.allium --scope thorough` (1 Loan, 2 Repayment, numbers up to 3, 10 steps).

## Bug: the fees balance is never reduced, so later repayments pay the fees again

**Guarantees broken:** `no-bucket-overpaid` (fails, 2 steps) and `in-order` (fails, 2 steps). The same two fail on `servicer.*`. The cause is in `Servicer.apply` (spec.allium, lines 102-108). The final `match` reduces `interest-due` and `principal-due`, but it never reduces `fees-due(loan(r))`. Every repayment on a loan is therefore charged the full original fees.

**Run 1 (`no-bucket-overpaid`):**
1. Loan l1 has fees-owed 1, interest-owed 1 and principal-owed 1. Repayments r1 and r2 are both on l1, each with amount 1.
2. `apply` r1 sends `allocated(r1, l1, fees 1, 0, 0, 0)`. fees-due stays 1.
3. `apply` r2 sees fees-due still 1 and sends `allocated(r2, l1, fees 1, 0, 0, 0)`.
4. Fees paid are now 2, but fees-owed is 1.

**Run 2 (`in-order`):**
1. The loan is the same. r1 has amount 1 and r2 has amount 2.
2. `apply` r1 allocates fees 1. fees-due stays 1.
3. `apply` r2 allocates fees 1 and interest 1.
4. For r2, interest > 0, so `in-order` requires the fees paid before it plus its own fees to equal fees-owed. That sum is 1 + 1 = 2, not 1, so the guarantee fails.

**Consequence:** a borrower is charged the fees again on every repayment. Interest and principal are applied later than they should be. The ledger also shows `no-bucket-overpaid` and `in-order` failing in the same cell.

**Fix:** add `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` to the `true` branch of the last `match`.

## Scope notes

- The `fast` scope (1 Repayment) cannot reach this bug. It reported "no violation within" for every claim, so the failure appears only at `thorough` or wider.
- At `thorough`, `applied-once`, `whole-amount-allocated` and `credit-only-when-clear` reported "no violation within". This is a search within scope, not a proof.
- The ledger run was not clean. It used the stored failed-proof search results, and the proof kernel proved only the vacuous queue-prefix claim.
