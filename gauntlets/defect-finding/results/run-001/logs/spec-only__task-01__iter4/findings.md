# Findings

## 1. `complete-only-if-handled-by-both` broken: the publisher counts acks, not acks per subscriber

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A notice is marked complete only once both subscribers have handled it.

**Cause:** `Publisher` keeps one counter, `acks(m)`. Both `on from-a.receive` (spec.allium:66-78) and `on from-b.receive` (spec.allium:80-92) add 1 to it, and the notice closes and `complete(m)` is sent when `acks(m) >= 2`. Nothing records which subscriber acked.

A subscriber also acks every copy of `for-x(m)` it receives, including duplicates (`done(m) == true -> acks.send(...)`, spec.allium:120-121). Two acks from the same subscriber are therefore enough to complete the notice.

**Concrete run** (`production`: lossy links, `most-sends := 3`):
1. `publish(m)` sends `for-a(m)` and `for-b(m)`, sets `stage(m) = open` and `sends(m) = 1`, and arms the timer.
2. `AnyTimeTimeout` may fire at any time. It fires before B has received `for-b(m)`. This can be because the out-b link lost the message (a budget of 1 is allowed), or simply because B has not yet taken it from the queue.
3. `on timer.fires`: `stage` is open and `sends(m) = 1 < 3`, so the publisher resends `for-a(m)` and `for-b(m)` and sets `sends(m) = 2`.
4. SubscriberA receives the first `for-a(m)`. It sets `done`, emits `handled-a(m)` and sends `ack-a(m)`. It then receives the resent `for-a(m)` and sends `ack-a(m)` again.
5. The publisher handles both `ack-a(m)` messages: `acks(m)` goes 1, then 2, so `stage(m) := closed` and `complete(m)` is sent.
6. B has handled nothing. This is possible because its first copy was lost and its resent copy is still queued or delayed. If the hub crashes and never restarts, B's resent copy is never needed for the completion to have happened.

The `completes` sequence then contains `complete(m)` while `b-handled` has no `handled-b(m)` at that point. In the run where B's messages are lost or delayed past the end of the trace, the guarantee is violated outright.

The same thing happens in mirror form with two `ack-b(m)` messages and no A handling.

**Fix direction:** track `acked-a(m)` and `acked-b(m)` as separate booleans, and complete only when both are true.

## Checked, no bug found
- `a-handles-once` and `b-handles-once` hold. Each subscriber guards `handled.send` with its own `done(m)` flag, and subscribers are not placed on the crashable hub, so `done` is never reset.
- A stale timer firing after cancel is harmless. `on timer.fires` checks `stage(m) == open`.
