# Findings

## 1. `b-handles-once` broken: SubscriberB only remembers the last notice

**Guarantee broken:** `Broadcast.b-handles-once`. Each notice is handled by B at most once.

**Cause:** `SubscriberA` keeps `done(m)` for every notice. `SubscriberB` keeps only `last : Notice?`. B's duplicate check (`last == some(m)`) therefore catches a resend only while that notice is the most recent one B handled. Once B handles a different notice, B forgets the earlier one.

**Run** (two notices, which `@[check fast := 1, thorough := 2]` allows, and no message loss):
1. The publisher runs `publish` for m1. It sends `for-b(m1)`, sets `sends(m1) = 1` and arms the timer for m1.
2. The publisher runs `publish` for m2. It sends `for-b(m2)` and arms the timer for m2.
3. The timer for m1 fires, which `AnyTimeTimeout` allows at any time. Stage(m1) is `open`, `sends(m1) < 3` and `b-acked(m1)` is false, so the publisher resends `for-b(m1)`.
4. `to-b` now holds `for-b(m1)`, `for-b(m2)`, `for-b(m1)`.
5. B receives `for-b(m1)`. `last` is none, so B sets `last = m1` and emits `handled-b(m1)`.
6. B receives `for-b(m2)`. B sets `last = m2` and emits `handled-b(m2)`.
7. B receives the resent `for-b(m1)`. `last == some(m2)`, not `some(m1)`, so B emits `handled-b(m1)` again.

`b-handled` now holds two events for m1, so the guarantee is violated.

A single dropped `ack-b` also triggers this. The loss budget is 1 per link, and a timer resend after m2 has been handled is enough.

**Fix:** make B track a per-notice `done(m)` like A.
