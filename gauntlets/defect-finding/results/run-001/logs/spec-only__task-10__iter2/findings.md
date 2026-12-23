# Findings

## Bug 1: `b-handles-once` is broken because SubscriberB only remembers the last notice

**Guarantee broken:** `Broadcast.b-handles-once`. Every notice is handled by B at most once.

**Cause:** `SubscriberA` keeps `done(m)` for each notice. `SubscriberB` keeps only `last : Notice?`, the most recent notice it handled. It treats a notice as a duplicate only if that notice is the latest one. A resend of an older notice, arriving after B has handled a different notice, looks new.

**Run**, using `production` (`lossy(ideal)`, `most-sends := 3`). Each link may lose one message.
1. The publisher runs `publish` for notice m1. It sends `for-b(m1)` and sets the timer for m1.
2. The publisher runs `publish` for notice m2. It sends `for-b(m2)` and sets the timer for m2.
3. B receives `for-b(m1)`. `last` is none, so B sets `last := some(m1)`, emits `handled-b(m1)` and sends `ack-b(m1)`.
4. B receives `for-b(m2)`. `last` is `some(m1)`, so B sets `last := some(m2)`, emits `handled-b(m2)` and sends `ack-b(m2)`.
5. The `back-b` link loses `ack-b(m1)`. This uses its one allowed loss.
6. The timer for m1 fires. The stage is still open, `sends(m1)` is 1 and `most-sends` is 3, so the publisher resends `for-b(m1)`.
7. B receives `for-b(m1)`. `last` is `some(m2)`, which is not `some(m1)`. B emits `handled-b(m1)` a second time.

`b-handled` now holds two events for m1, so `b-handles-once` is false.

A resend of m1 (step 6) is the normal retry path. It needs no crash. Only one lost ack and two notices in flight are required.
