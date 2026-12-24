# Findings

No bugs found that I am confident of.

## What I checked
- `allium-explore spec.allium` (default scope: 2 loans, 2 repayments, numbers up to 1, 6 steps): all 5 guarantees (applied-once, whole-amount-allocated, no-bucket-overpaid, in-order, credit-only-when-clear), as stated on `Servicing` and on `Servicer`, had no violation within scope.
- `--numbers 3 --size Loan=1 --size Repayment=2`, which exercises partial payments across the buckets and several repayments on one loan: still no violation within scope.
- These are bounded searches, not proofs for every size. The checker proved no claim for every size. The only proof was the vacuous queue-prefix claim.

## Manual reading of `Servicer.apply`
- Each bucket gets min(left, due), taken in the order fees, interest, principal. The remainder becomes credit, so the four parts sum to the amount.
- Each `due` only falls by what was allocated, and the allocation never exceeds it, so no bucket is overpaid.
- A repayment is applied once, because `applied(r)` guards the action.
- Later repayments on the same loan see reduced dues, and the cumulative checks in the guarantees stay consistent with that.
