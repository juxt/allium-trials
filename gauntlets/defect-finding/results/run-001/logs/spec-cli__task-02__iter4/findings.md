# Findings

No bugs found in the three formal guarantees: `debited-at-most-once`, `credited-at-most-once` and `completed-only-if-credited`.

`allium-explore` found no counterexample. I ran the default scope, then `--size 2 --steps 14 --numbers 2`, then `--size 1 --steps 22`.
These are bounded searches, not proofs. The other claims (`*.received-is-a-prefix-of-sent`) were proved, but only vacuously, because nothing in the scope triggered them.

My reading of the design agrees with the search:
- Debit and instruction happen in one journaled step, guarded by `step == idle`.
- The receiver dedupes on a journaled `seen(seq)`, and `next-seq` is journaled.
- A completion is only sent after an ack, and the receiver sends the credit before it acks.

## Observation, not reported as a bug
The header says the sender "escalates a transfer it cannot confirm", but no formal guarantee states this. If the sender crashes while a transfer is `waiting`, the volatile `scratch.seq-of` is lost. A later timer fire then hits the `none -> ()` arm, which neither resends nor escalates. Nothing restarts the crashed components in this wiring either. The transfer stays `waiting` forever, with no completion and no escalation. Safety is unaffected, and I did not report it as a bug because no stated guarantee covers it.
