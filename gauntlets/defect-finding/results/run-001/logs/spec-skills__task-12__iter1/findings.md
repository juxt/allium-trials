# Findings

## Bug: `apply` never reduces `fees-due`, so fees are charged again on every later repayment

Guarantees broken: `no-bucket-overpaid` (and `in-order`).

In `Servicer.apply`, the closing `match` reduces `interest-due` and `principal-due` but never `fees-due`. The loan's fee balance therefore stays at its original value after a repayment.

Counterexample. The checker found it at `--scope thorough`, where `no-bucket-overpaid` and `in-order` (and their `servicer.` copies) fail in 2 steps. Under the default scope (one repayment) nothing fails.
1. Take loan l1 with fees-owed 1, interest-owed 1, principal-owed 1. Take two repayments, r1 and r2, both on l1, each with amount 1.
2. `apply(r1)`: 1 goes to fees, so to-fees=1. The allocation is sent, but `fees-due(l1)` stays 1.
3. `apply(r2)`: `fees-due` still reads 1, so the second 1 also goes to fees. fees-paid is now 2, above fees-owed 1, which breaks `no-bucket-overpaid`.

`in-order` fails in the same run. Fees were paid twice, so later interest or principal is allocated on a loan where fees-paid exceeds fees-owed. The check `fees-paid + x.fees == fees-owed` then does not hold.

Fix: add `fees-due(loan(r)) := fees-due(loan(r)) - to-fees(r)` to the final branch.

Checker verdicts: `no-bucket-overpaid` and `in-order` read "fails (2 steps)"; the other claims read "no violation within" at `thorough`, which is not a proof.
