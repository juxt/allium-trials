# Findings

No bugs found that I am confident of.

The spec states three guarantees, all in `Broadcast`: `complete-only-if-handled-by-both`, `a-handles-once` and `b-handles-once`. I checked each against the spec and the libraries it imports.

- **`a-handles-once` and `b-handles-once`:** Each subscriber keeps `done(m)` in plain component state. Neither subscriber is placed on the hub machine, so neither can crash and lose that state. Resent `for-a` and `for-b` messages only re-send the ack. `handled` is sent only on the `done(m) == false` branch.
- **`complete-only-if-handled-by-both`:** `complete(m)` is sent only when both `a-acked(m)` and `b-acked(m)` are true. Each of those is set only by an ack from a subscriber, and a subscriber sends its ack after it has sent `handled`. Abandoning sets `stage` to `closed`, so later acks are ignored and no `complete` follows an abandon.
- **Hub crash:** `progress` is a `TransactionalStore`, which keeps its contents across a crash. Losing the timer or the publisher on a crash can stall a notice. Stalling is a liveness problem, and no stated guarantee covers liveness.
- **Late timer firing:** A firing that escapes a cancel is harmless. The handler checks `stage(m) == open`, and `stage` is `closed` after a cancel.
- **Queue capacity:** The behaviour of the bounded queues (capacity 3 and 4) when full is not defined here. I could not show any run that breaks a stated guarantee.
