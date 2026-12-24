# Findings

## 1. `b-handles-once` is broken: SubscriberB only remembers the last notice it handled

**Guarantee broken:** `Broadcast.b-handles-once`. For every notice, `b-handled` has at most one event for it.

**Cause:** `SubscriberA` keeps `done(m)` per notice. `SubscriberB` (spec.allium:136-148) keeps only `last : Notice?`. It treats `for-b(m)` as a duplicate only if `m` is the most recently handled notice. Once B has handled a different notice, a later duplicate of an earlier notice is handled again.

**Steps (two notices, `n1` and `n2`; no loss or crash needed):**
1. `publish(n1)` sends `for-b(n1)` and `for-a(n1)`, sets `sends(n1) = 1`, and arms the timer for `n1`.
2. `publish(n2)` does the same for `n2`.
3. B receives `for-b(n1)`. `last` is none, so B sets `last := some(n1)` and emits `handled-b(n1)`.
4. B receives `for-b(n2)`. `last != some(n2)`, so B sets `last := some(n2)` and emits `handled-b(n2)`.
5. The timer for `n1` fires. `AnyTimeTimeout` may fire at any time, and the ack-b(n1) from step 3 may still be in flight or lost. `stage(n1)` is `open`, `sends(n1) = 1 < 3` and `b-acked(n1)` is false, so the publisher resends `for-b(n1)`.
6. B receives the resent `for-b(n1)`. `last` is `some(n2)`, which differs from `n1`, so B emits `handled-b(n1)` a second time.

`b-handled` now holds two `handled-b(n1)` events, which violates `b-handles-once`.

Loss makes this more likely. For example, `back-b` loses `ack-b(n1)`, so the retry is needed.

**Fix:** keep per-notice state in B, as A does, for example `done(m) : Boolean`.
