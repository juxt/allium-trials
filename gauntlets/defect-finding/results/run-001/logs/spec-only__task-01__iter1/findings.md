# Findings

## Bug 1: `complete-only-if-handled-by-both` is broken because acks are counted without regard to who sent them

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A notice is marked complete only once both subscribers have handled it.

**Cause:** `Publisher` keeps one counter, `acks(m)`, and both `on from-a.receive` and `on from-b.receive` increment it. It closes the notice and sends `complete(m)` when `acks(m) >= 2`. Nothing records which subscriber an ack came from. `SubscriberA` also re-acks every duplicate `for-a(m)` it receives (the `done(m) == true` branch). Two acks from A alone therefore reach the threshold.

**Run** (the `production` world: each link can lose 1 message, `most-sends := 3`):
1. `publish(m)` sends `for-a(m)` and `for-b(m)`, sets `stage(m) = open` and `sends = 1`, and sets the timer.
2. `for-a(m)` is delivered. A handles it, emits `handled-a(m)` and sends `ack-a(m)`.
3. The `out-b` link loses `for-b(m)`. This uses its single loss, which is allowed.
4. The publisher receives `ack-a(m)`, so `acks(m) = 1`.
5. The timer fires. The publisher resends `for-a(m)` and `for-b(m)` and sets `sends = 2`.
6. A receives the duplicate `for-a(m)`. It has `done(m) = true`, so it sends `ack-a(m)` again.
7. The publisher receives the second `ack-a(m)`, so `acks(m) = 2`. It sets `stage(m) = closed`, cancels the timer and sends `complete(m)`.
8. B is never handled. The resent `for-b(m)` can stay undelivered in its queue, since no progress is promised. B can also have no further sends, because the stage is now closed and no more resends happen.

The run has `complete(m)` in `completes`, and no `handled-b(m)` in `b-handled`.

**Variant without link loss:** A's ack can be duplicated by a resend after a slow ack. B's `for-b` is then still queued or delayed. The publisher closes on A's two acks before B has handled anything.

**Fix direction:** track acks per subscriber, for example `acked-a(m)` and `acked-b(m)` booleans. Close the notice only when both are true.

## Not found

`a-handles-once` and `b-handles-once` hold. Each subscriber's `done(m)` check deduplicates redelivery, and subscribers have no crash or reset path.
