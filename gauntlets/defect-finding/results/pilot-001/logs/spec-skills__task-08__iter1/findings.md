# Findings

No bug found that I am confident of.

Checked with `allium-explore` at the default scope and at `--size 2 --steps 10`. A wider run (`--steps 16 --numbers 3 --por`) also found no violation of either contract guarantee. It did not settle them.

- `one-holder-per-term` and `terms-never-go-back` (contract `Leadership`): "unknown within". The searches were cut short, no counterexample was found, and the proofs are incomplete.
  - The term counter is in a persistent store, so it survives a coordinator crash.
  - The coordinator never restarts after a crash.
  - With `tolerance := 0` the register accepts only writes with `t >= highest`. `highest` is in a persistent store.
  - By reading, I cannot construct a violation.
- The checker reports `deadlock-free` failing, after 4 steps at size 2. That check is the tool's own, not a guarantee the spec states. The trace is two hand-overs, a grant lost, then a third hand-over. It ends with the `grants` queue full and "no step can happen", yet `nodes` can still receive. I read it as an artefact of the queue/lose model and don't report it as a bug.
- The `refused` path (`t + tolerance < highest`) is never exercised in the scope. That is a coverage gap, not a bug.
- `tolerance` is a free parameter. Any value above 0 would break `terms-never-go-back`, since the register would accept an earlier term. `production` uses 0, so I don't report it.
