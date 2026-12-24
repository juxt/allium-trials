# Findings

## Bug 1: `b-handles-once` is broken because SubscriberB only remembers the last notice

**Guarantee broken:** `b-handles-once`. For every notice, `b-handled` has at most one `handled-b` event for it.

**Cause:** `SubscriberB` (spec.allium:136-148) deduplicates with a single slot, `last : Notice?`. It treats `for-b(m)` as a duplicate only if `m` is the most recent notice it handled. `SubscriberA` keeps a per-notice `done(m)`, so it doesn't have this problem.

**Run**, using the `production` configuration. Each link may lose 1 message, `most-sends` is 3, and `Notice` has several instances.
1. The publisher runs `publish` for notice m1. It sends `for-a(m1)` and `for-b(m1)`, sets `sends(m1) = 1` and sets the timer.
2. The publisher runs `publish` for notice m2 and sends `for-a(m2)` and `for-b(m2)`.
3. B receives `for-b(m1)`. It emits `handled-b(m1)`, sets `last = some(m1)` and sends `ack-b(m1)`.
4. The `back-b` link loses `ack-b(m1)`. That is its one allowed loss.
5. B receives `for-b(m2)`. It emits `handled-b(m2)`, sets `last = some(m2)` and sends `ack-b(m2)`.
6. The timer for m1 fires. `stage(m1)` is open, `sends(m1) = 1` is below 3, and `b-acked(m1)` is false. The publisher resends `for-b(m1)`.
7. B receives `for-b(m1)`. Now `last == some(m2)`, which is not `some(m1)`, so B takes the "false" branch and emits `handled-b(m1)` a second time.

`b-handled` now holds two `handled-b(m1)` events. This breaks `b-handles-once`.

The same thing happens without any message loss if the timer fires early. `AnyTimeTimeout` may fire at any time after it is set. The publisher then resends `for-b(m1)` after B has moved on to m2.
