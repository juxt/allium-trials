# Findings

No bugs I am confident of.

Checker runs (`allium-explore spec.allium --libraries libraries`):
- Default scope (1 of each type, 6 steps): `one-holder-per-term`, `terms-never-go-back` and `grants.received-is-a-prefix-of-sent` read "no violation within". `deadlock-free` also reads "no violation within". `applies.received-is-a-prefix-of-sent` reads "proved, assuming, vacuous: never triggered".
- `--scope fast`: same verdicts.
- `--scope thorough`: the four searched claims read "unknown within", because the search was cut short (not a counterexample). Nothing was found.
- No counterexample appeared in any run. These are bounded searches, not proofs.

My own reading, not checker output: with `tolerance := 0`, the register accepts a write only when its term is at least the highest accepted, so `terms-never-go-back` should hold. A non-zero `tolerance` would break it, but `Cluster` is only instantiated with 0 (`production`). I could not show a run that breaks any guarantee.
