# Findings

No bug found that I am confident of.

Checked: `one-holder-per-term` and `terms-never-go-back` of `Leadership`, on `production` (tolerance 0, one loss per link, one crash per machine with recovery).

- The checker reported both claims "unknown within scope". Its searches were cut short, and no counterexample turned up. This is not a proof.
- Manual reasoning:
  - The coordinator's term lives in a transactional store, so it survives a crash. Only the cache `holder` resets, which can at worst cause an extra hand-over with a fresh term.
  - The register's `highest` is in a transactional store, and with tolerance 0 it refuses any write from a term below `highest`. Applied terms therefore never decrease.
- The checker also reported `deadlock-free` failing in 4 steps. It is not a stated guarantee of the spec. The reported deadlock looks like an artefact, because `grants.receive` is still enabled in the final state. I am not confident it is a real bug, so I am not reporting it.
- Larger scopes (3 nodes, numbers up to 2, 12 to 14 steps) did not finish within the time limits, so nothing is established there.
