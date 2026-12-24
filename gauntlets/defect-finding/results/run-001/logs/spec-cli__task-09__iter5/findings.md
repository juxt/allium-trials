# Findings

No bugs found.

I ran `allium-explore spec.allium --libraries libraries` at the default scope, at `--steps 14` and at `--steps 24 --size 2`. No stated guarantee was violated:

- `complete-only-if-handled-by-both`, `a-handles-once` and `b-handles-once` all show "no violation within" the scope.
- `deadlock-free` also shows no violation.
- The three queue prefix claims are proved, but they are vacuous: nothing in the scope triggers them.

None of the three `Broadcast` guarantees is proved for every size. Each has open proof obligations, so the result is "no violation within scope" and not a proof.

I also read the spec for a break the search might miss and found none:

- A subscriber sends `handled` before it acks, so an ack implies a handle.
- A subscriber's `done` flag stops it handling a resend twice.
- The publisher completes a notice only after both acks.
- A late ack after `abandoned` is ignored, because the stage is already `closed`.
- A hub crash only stops the publisher, its timer and its store. It does not duplicate or invent a handle or a completion.

A weak point is that the hub's `together` failure assumption could not be re-checked within its limits. That recheck was cut short, and no run broke the claims.
