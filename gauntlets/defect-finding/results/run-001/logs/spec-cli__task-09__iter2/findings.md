# Findings

No bugs found with confidence.

`allium-explore` was run on the default scope, then at size 2 with 14 and 24 steps. None of the stated guarantees was violated:

- `complete-only-if-handled-by-both`
- `a-handles-once`
- `b-handles-once`
- `deadlock-free`

An ack is only sent after the subscriber has handled the notice. Each subscriber dedups on `done`. The publisher stops resending once the stage is `closed`. Together these keep the three guarantees true, including with message loss and a hub crash.

The searches are bounded, so this is not a proof. The prefix claims were reported as proved, but they were vacuous.
