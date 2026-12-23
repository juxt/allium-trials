# Findings

No bugs found that I am confident of.

## What was checked
- `allium-explore spec.allium` (spec's own scope): all five `Charging` guarantees, and their `production.*` copies, read "no violation within". The two queue prefix claims read "proved, assuming, vacuous: never triggered". Run was clean (2 proved, 10 explored, 0 trusted). "No violation within" is not a proof.
- A wider scope (Payment=3, Account=2, Currency=2, numbers 3, steps 8) ended "unknown within, vacuous: never triggered" for the five guarantees. That run is unsettled and shows nothing either way.

## Manual reading (my reading, not the tool's)
`Pricing.charge` fires once per payment (stage guard). The fee is min(applicable fee, cap - used). `used` is then increased by that fee, so the cap holds. The debit is cost + fee, sent together with the fee. I found no run that breaks any guarantee.

Note: `given home` is unused. This is not a guarantee violation.
