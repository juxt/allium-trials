# Findings

I found no bugs in `spec.allium` that I am confident of.

The spec states three guarantees in `Broadcast`. Each one holds in every run I could construct.

- **`a-handles-once` and `b-handles-once`:** Each subscriber keeps a `done(m)` flag. It sends `handled` only when the flag is false, and it sets the flag in the same step. Subscribers are not placed with `fails-with`, so no crash resets the flag. Retransmissions, duplicate deliveries and lost acks only make the subscriber re-ack. They never make it handle a notice again.
- **`complete-only-if-handled-by-both`:** The publisher sends `complete(m)` only after it has recorded both `ack-a(m)` and `ack-b(m)`. A subscriber sends an ack only in the step where it has handled the notice, or after it has already done so. So a `handled` event for each side always exists before the `complete`. Crashes of the hub, lost messages, a timer that fires after a cancel, and the abandon path don't change this. Abandoning sets `stage` to `closed`, so later acks are ignored.

Some things look odd, but none of them breaks a stated guarantee:

- The publisher is `Crashable` but not `Recoverable`, so after a hub crash it never restarts. The spec makes no liveness guarantee, so nothing is violated.
- `complete` is never sent twice, because `stage` goes to `closed` first.
