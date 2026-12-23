# Findings

No bugs found.

I ran `allium-explore spec.allium --libraries libraries` at the default scope, then at `--size 2 --steps 24`. No claim was refuted. The three guarantees have no counterexample within that scope: `complete-only-if-handled-by-both`, `a-handles-once` and `b-handles-once`. The `deadlock-free` check also found no violation.

These are bounded searches, not proofs. The proof search left four obligations open for the first guarantee and one each for the other two.

Reasoning from the spec agrees with the search:
- A subscriber sends an ack only after it has recorded `done` and emitted its `handled` event. The publisher sets `stage` to closed with a `complete` only after both acks have arrived. So a `complete` always follows both handled events.
- Each subscriber's `done` flag stops it emitting a second handled event when a resend or duplicate arrives. The subscribers are assumed never to fail.
- A hub crash is permanent and stops the publisher, store and timer together. It cannot cause a `complete` or a duplicate handling.
- Abandoning a notice (the `abandoned` event) is not covered by any guarantee.
