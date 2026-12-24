# Findings

No bugs found. The three guarantees of `Broadcast` (complete-only-if-handled-by-both, a-handles-once, b-handles-once) and deadlock-freedom showed no violation within scope in `allium-explore`. I ran the default scope and a wider one (size 2, 14 steps, numbers 3). The re-check without the "together" failure model was cut short on the wider run, with no violation found. Reading the spec by hand gave no counterexample either: acks are only sent after `handled` is emitted, subscriber `done` state is never lost, and publisher state is kept in a store that survives the hub crash.

Caveat: this is bounded search plus review, not a proof of the first three claims.
