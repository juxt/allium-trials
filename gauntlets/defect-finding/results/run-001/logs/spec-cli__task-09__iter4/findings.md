# Findings

No bugs found that I'm confident of.

The guarantees are `complete-only-if-handled-by-both`, `a-handles-once` and `b-handles-once`. A review of `spec.allium` found no run that breaks them:

- A subscriber acks only after it records `done(m)`, and it records that once. Subscribers are not placed on the crashing machine, so `done` is never lost. This is why handling happens at most once, even when the publisher resends.
- The publisher sends `complete` only from `open`, and only after it has recorded both acks. Each ack follows a handle. Abandoning moves the stage to `closed`, so a notice can't be completed afterwards.
- Escaped or stale timer firings are ignored unless the stage is `open`.

`allium-explore` found no violation. I ran it at the default scope and at `--size 2 --steps 14`. Both searches are bounded, not proofs. The re-check without the "together" failure assumption was cut short at the wider scope, with no run breaking a claim within its limits. The three prefix claims were proved, but vacuously, because nothing in the scope triggered them.
