# Findings

No bugs found.

## What I checked
- Ran `allium-explore spec.allium --size 2 --numbers 3 --steps 8`. The scope was every instance up to 2 loans and 2 repayments, amounts up to 3, and runs up to 8 steps.
- All five guarantees held for both the `Book` and the `Servicer`: `applied-once`, `whole-amount-allocated`, `no-bucket-overpaid`, `in-order` and `credit-only-when-clear`. The tool reported "no violation within" the scope for each.
- The tool reported that every reachable state was explored in fewer than 8 steps, so longer runs would find nothing new at these sizes.
- I did not complete a run at the default scope. It exceeded the time limit, so I stopped it.

## Reasoning
- `apply` fires once per repayment, guarded by `applied`.
- The fees, interest and principal parts are each the smaller of what is left and what is due.
- The remainder becomes credit, so the four parts always sum to the repayment amount.
- The final `match` guard in `apply` always holds, because each part was capped by its due amount. The dues therefore never go negative, and no bucket is overpaid across repayments.
- A later bucket receives money only when the earlier one was paid in full.
- Credit arises only when the principal is cleared.

## Limits
- This is a bounded search, not a proof. The search covered at most 2 loans and 2 repayments, and the proofs were left open.
- It does not rule out a counterexample that needs larger instances.
