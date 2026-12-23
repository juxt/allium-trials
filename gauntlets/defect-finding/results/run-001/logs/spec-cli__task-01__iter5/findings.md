# Findings

## Bug 1: `complete-only-if-handled-by-both` can be broken by duplicate acks from one subscriber

**Guarantee broken:** a notice is marked complete only once both subscribers have handled it (`Broadcast.complete-only-if-handled-by-both`). `allium-explore` reports this claim as failing, with a 6-step counterexample.

**Cause:** `Publisher` counts completion with one shared counter, `acks(m)`. Both `from-a.receive` and `from-b.receive` increment it, and the stage closes at `acks(m) >= 2`. The counter doesn't record which subscriber acked. `SubscriberA` also re-acks every re-delivery (`done(m) = true -> acks.send(ack-a(m))`). So two acks from A are enough to complete the notice.

**Run (no message loss needed):**
1. `publish(m)` sends `for-a(m)` and `for-b(m)`, sets stage to `open` and sets the timer.
2. A receives `for-a(m)`, handles it and sends `ack-a(m)`. B has not yet received `for-b(m)`, or its copy was lost by `out-b`.
3. The publisher receives the ack, so `acks(m) = 1`.
4. `timer.fires(m)` (AnyTimeTimeout can fire at any time). `sends(m) = 1 < 3`, so the publisher resends to A and B.
5. A receives the second `for-a(m)` and sends another `ack-a(m)`.
6. The publisher receives it, so `acks(m) = 2`, stage becomes `closed`, and `complete(m)` is sent. B has never handled `m`, because `b-handled` is empty.

**Fix:** track acks per subscriber, for example `acked-a(m)` and `acked-b(m)` booleans, and close only when both are true.

## Not found
`a-handles-once` and `b-handles-once` showed no violation within the search scope. The explorer's scope was small, so this is not a proof.
