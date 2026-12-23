# Findings

No bugs found that I am confident of.

I ran `allium-explore spec.allium --libraries libraries` at the derived scope. I also ran it at 3 nodes, 10 steps, and at 2 nodes, 2 values, numbers up to 3 and 14 steps. For `production` (tolerance 0, one loss per link, one crash per machine) the results were:

- `one-holder-per-term`: no violation within scope.
- `terms-never-go-back`: no violation within scope. With tolerance 0 the register accepts only terms >= `highest`, so accepted terms are non-decreasing.
- `grants.received-is-a-prefix-of-sent`: no violation within scope.
- `deadlock-free`: no violation within scope.
- `applies.received-is-a-prefix-of-sent`: proved, but vacuous (never triggered).

I also reasoned through the design by hand. I found no run that breaks either `Leadership` guarantee:

- The term counter lives in a transactional store, so a coordinator crash does not reset it.
- The register's `highest` lives in a transactional store, so a register crash does not reset it.

Caveats:

- These are search results within a bounded scope, not proofs.
- `Cluster` takes `tolerance` as a parameter. A nonzero value would let `terms-never-go-back` fail, but `production` fixes it at 0, so I did not count that as a bug.
- The checker never reaches the `refused` branch in any run, so that branch is untested.
- Restarts of the coordinator and register are outside every verdict, because nothing in the spec restarts them.
