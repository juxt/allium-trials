# Findings

No bug found that I am confident of.

Checked `production` (tolerance 0, lossy links) with `allium-explore spec.allium --libraries libraries`:
- Default scope, and a wider one (Node=2, Key=1, numbers up to 2, 16 steps).
- Both guarantees, `one-holder-per-term` and `terms-never-go-back`, show "no violation within" the scope. Neither is proved for every size.
- `deadlock-free` also shows no violation within scope.
- The refusal path was reached at the wider scope. It was never taken at the default scope, which has only one node.

Reasoning behind the result:
- The term counter lives in a transactional store that survives a coordinator crash. Only the holder cache is lost, and that costs a redundant new term, never a repeated one.
- The register's `highest` fence is also transactional. With tolerance 0 it refuses any write of an earlier term, and the queues are FIFO.

Not claimed as bugs:
- `hand-over` reads `term` after `term := term + 1` in the same step. The tool flags this. Either reading of it keeps terms unique.
- `Register` accepts earlier terms whenever tolerance is above 0, which would break `terms-never-go-back`. Only tolerance 0 is deployed, so this is a latent hazard and not a reachable run.
- The library models never restart crashed components, and the spec does not use power cuts. Restart behaviour is therefore not covered by these results.
