# Findings

## 1. A notice can be marked complete when subscriber B has never handled it

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. This guarantee is part of what `Fanout` satisfies.

**Cause:** `Publisher` keeps one counter, `acks(m)`. The `from-a.receive` and `from-b.receive` handlers both add 1 to it. Each handler closes the notice and sends `complete(m)` once `acks(m) >= 2`. Nothing records which subscriber sent each ack. SubscriberA re-acks every duplicate `for-a(m)` it receives (`done(m) == true -> acks.send(ack-a(m))`). So two acks from A alone are enough to complete the notice.

**Steps** (`production`: `most-sends := 3`, each link may lose up to 1 message):
1. `publish(m)` sends `for-a(m)` and `for-b(m)`. It sets `stage(m) = open` and `sends(m) = 1`, then arms the timer.
2. The out-b link loses `for-b(m)`. Without loss, the same run works if B's delivery is simply still pending. SubscriberB never handles `m`, so `b-handled` has no `handled-b(m)`.
3. SubscriberA receives `for-a(m)`, handles it, and sends `ack-a(m)`. The publisher receives it, so `acks(m) = 1`.
4. The timer fires, because `AnyTimeTimeout` may fire at any time while armed. The publisher sees `stage == open` and `sends(m) = 1 < 3`. It resends `for-a(m)` and `for-b(m)`, and sets `sends(m) = 2`.
5. SubscriberA receives the duplicate `for-a(m)`. It has `done(m) = true`, so it sends `ack-a(m)` again.
6. The publisher receives the second `ack-a(m)`. Now `acks(m) = 2`, so it sets `stage(m) = closed`, cancels the timer, and sends `complete(m)`.
7. `completes.sent` contains `complete(m)`. `b-handled.sent` contains no `handled-b(m)`, because the resent `for-b(m)` is still in flight or was lost too. The count is 0, so the guarantee is violated.

The same fault applies in the other direction. Duplicate acks from B can complete a notice A has not handled.

**Fix direction:** track acks per subscriber, for example `acked-a(m)` and `acked-b(m)` booleans. Complete only when both are true.
