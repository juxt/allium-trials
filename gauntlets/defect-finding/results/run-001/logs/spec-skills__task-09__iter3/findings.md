# Findings

No bugs found that I am confident of.

I ran `allium-explore spec.allium --libraries libraries` at the derived scope, at `--scope thorough`, and at `--size 2 --steps 12`. In each run:
- `complete-only-if-handled-by-both`, `a-handles-once`, `b-handles-once` and `deadlock-free` read "no violation within". That is a bounded search, not a proof.
- The three `received-is-a-prefix-of-sent` claims read "proved, assuming, vacuous: never triggered", so they cover nothing that happens.
- No claim failed.

My reading of the spec, which the tool did not check, also gives no counterexample:
- Subscribers `a` and `b` are not on `hub`, so they never crash. Each one sets `done(m)` before it sends the handled event and the ack, so each handles a notice at most once.
- The publisher completes a notice only after receiving both acks. An ack is only sent after the matching handled event, so completion implies both handled events.
- Abandoning a notice emits `Abandoned`, never `Complete`.

The spec makes no liveness or progress guarantee, so a publisher crash that stalls resends is not a violation of any stated guarantee.
