# Findings

No bug found that I am confident of.

Checked with `allium-explore spec.allium --no-cache` at the default scope and at `--size 2 --numbers 3 --steps 8`. The spec has no `libraries/` directory, so none was loaded.

- All five `Charging` guarantees, for `Bank` and for `production`, got "no violation within" the scope. This is a search result, not a proof.
- The two queue prefix claims got "proved, assuming, vacuous: never triggered", so they cover nothing that happens.
- The run was clean: 2 proved, 10 explored, 0 trusted.

Reading `Pricing.charge` by hand, I found no run that breaks a guarantee. `used(a)` never exceeds `cap(a)`. Each fee is at most the applicable domestic or foreign fee. `stage` makes each payment charge once. Each debit equals `cost + fee`.

One thing the tool flagged (`--reads-after-writes`): lines 84–86 read `fee(p)` after `fee(p) := ...` in the same step. This is only a concern if a step reads the old value, and the search would have found a cap or debit violation in that case. It found none, so I report no bug.

Not checked: sizes beyond the scope, and whether the spec matches the intended prose.
