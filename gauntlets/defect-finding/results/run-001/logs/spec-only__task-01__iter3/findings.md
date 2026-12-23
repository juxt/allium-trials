# Findings

## Bug 1: `complete` can be sent before one subscriber has handled the notice

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A notice is marked complete only once both subscribers have handled it.

**Cause:** `Publisher` keeps one counter, `acks(m)`, and the `from-a.receive` and `from-b.receive` handlers both increment it. It closes the notice and sends `complete(m)` when `acks(m) >= 2`. It never records which subscriber acknowledged. Subscribers re-ack every duplicate `for-x(m)` (`done(m) == true -> acks.send(...)`). Two acks from the same subscriber therefore satisfy the threshold.

**Run (production config: each link may lose 1 message, `most-sends := 3`):**
1. `publish` for notice `m`. The publisher sends `for-a(m)` and `for-b(m)`, sets `stage(m) = open` and `sends(m) = 1`, and arms the timer.
2. The `out-b` link loses `for-b(m)`. This uses its one allowed loss. Link delay is also unbounded, so B could instead just not have received it yet.
3. A receives `for-a(m)`. It sets `done(m)`, emits `handled-a(m)` and sends `ack-a(m)`. The publisher receives it, so `acks(m) = 1`.
4. `AnyTimeTimeout` fires. This is allowed at any point after `set`. The publisher sees `stage == open` and `sends(1) < 3`. It resends `for-a(m)` and `for-b(m)`, sets `sends = 2` and re-arms the timer.
5. A receives the duplicate `for-a(m)`. `done(m)` is already true, so it sends `ack-a(m)` again. The publisher receives it, so `acks(m) = 2`.
6. The publisher sets `stage(m) := closed`, cancels the timer and sends `complete(m)`.

At step 6, `handled-b` contains no event for `m`. B has not handled the notice, because its first message was lost and the resent one is still in transit or has not been processed. `completes` therefore holds an event for `m` while `b-handled` has none. The guarantee is violated.

The same thing happens in reverse if B is acked twice and A has not handled the notice.

**Fix direction:** track acks per subscriber, for example `acked-a(m)` and `acked-b(m)` booleans. Complete only when both are true.

## Checked, no bug found
- `a-handles-once` and `b-handles-once` hold. The subscribers keep `done(m)` and are not placed on a crashable machine, so they never forget it.
- Abandonment closes the stage, so a notice is never both abandoned and completed.
