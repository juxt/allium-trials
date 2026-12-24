# Findings

No bug found that I am confident of.

Checked with `allium-explore spec.allium`. The directory has no `libraries/` folder, and the spec imports nothing.

- **Default scope** (1 of each type, numbers up to 1, 6 steps): no violation for any of the five `Charging` guarantees, on `Pricing` or on `production`.
- **Wider scope** (`--size 2 --numbers 3 --steps 8`, 797,088 explorations): no violation for any claim.
- **Proofs**: none of the five guarantees was proved for every size, so "no violation" holds only within those scopes.
- **Reads after writes**: `--reads-after-writes` lists `fee(p)` as read after being set in the same step (lines 84-86). I treated this as a note, not a bug. The explorer evaluates the step in order, and I did not see it break a guarantee.

## Observation, not reported as a bug
`debit-is-cost-and-fee` adds `cost(p)` and the fee as plain `Money`. The `Money` type has no currency. For a foreign-currency payment, the cost is in the payment's currency and the fee is in the account's currency. That mixes units, but the spec never says the amounts share a unit. I could not show a run that breaks a stated guarantee, so I am not claiming it.
