# Findings

No bugs found that I am confident of.

## What I checked
- `allium-explore spec.allium --libraries libraries --steps 12` (2 Node, 2 Key, numbers up to 1): no violation of
  `one-holder-per-term` or `terms-never-go-back` for `production` (tolerance 0, one lost grant, one lost write, one
  crash per machine). `deadlock-free` and the queue-prefix claims also had no violation.
- A wider run (`--numbers 3 --steps 14`) hit the 250 s cap and was inconclusive. Nothing was refuted, but nothing was
  settled either.

## Reasoning
- `one-holder-per-term`: the term counter lives in the transactional `terms` store, which survives a crash. Only the
  `holder` cache is volatile, and losing it can only make the coordinator grant a fresh, higher term. Terms stay unique.
- `terms-never-go-back`: with `tolerance := 0` the register accepts only `t >= highest`, and `highest` only rises.
  This relies on `tolerance` being 0. With `tolerance > 0`, `highest := t` could lower the fence. No checked
  configuration uses that.

None of this is a proof. The search was bounded and the proofs were not completed.
