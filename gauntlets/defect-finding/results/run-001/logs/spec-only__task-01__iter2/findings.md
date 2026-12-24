# Findings

## 1. A notice can be marked complete when subscriber B has never handled it

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. The spec's own header says a notice is complete "once both have" acknowledged.

**Cause:** `Publisher` keeps one counter, `acks(m)`. Both `on from-a.receive` and `on from-b.receive` add 1 to it, and the publisher closes the notice when `acks(m) >= 2`. It never records which subscriber sent each ack. Two acks from A therefore count the same as one ack from each. `SubscriberA` deliberately re-acks every duplicate `for-a` (the `done(m) == true` branch sends `ack-a`), so A can easily send two acks.

**Run** (`production`: each link may lose 1 message, `most-sends` = 3):
1. `publish(m)`. The publisher sends `for-a(m)` and `for-b(m)`, sets `stage = open` and `sends = 1`, and sets the timer.
2. The `out-b` link loses `for-b(m)`. This uses its single allowed loss.
3. A receives `for-a(m)`, sets `done(m)`, emits `handled-a(m)` and sends `ack-a(m)`. The publisher receives it, so `acks(m) = 1`.
4. The timer fires. `stage` is still open and `sends (1) < 3`, so the publisher resends `for-a(m)` and `for-b(m)`.
5. A receives the duplicate `for-a(m)`. `done(m)` is true, so it sends `ack-a(m)` again. The publisher receives it, so `acks(m) = 2`. It sets `stage = closed`, cancels the timer and sends `complete(m)`.
6. At this point `b-handled` has no `handled-b(m)`, so `complete(m)` has been emitted with B's handled count at 0. The resent `for-b(m)` can still be in flight, and `stage` is closed, so the timer will not fire again. Because the notice is already closed, the publisher never waits for B.

If the second `for-b(m)` is also lost, or the hub crashes, B never handles the notice at all. The publisher then has announced completion for a notice only A received.

The same problem occurs without any loss. If the first `ack-a` is delayed until after a resend, A's duplicate ack brings the count to 2 before B's ack arrives.

**Fix direction:** track acknowledgement per subscriber, for example separate `acked-a(m)` and `acked-b(m)` flags. Close the notice only when both are set.

## Checked and found sound

- `a-handles-once` and `b-handles-once`: each subscriber's `done(m)` flag guards its `handled` send. The subscribers are not `Crashable` and are not placed on the hub, so the flag is never lost.
- The publisher's state is in a `TransactionalStore`, and the hub crash handler leaves it intact.
