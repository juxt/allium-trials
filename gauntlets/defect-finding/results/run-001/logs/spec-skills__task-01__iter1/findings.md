# Findings

## 1. `complete-only-if-handled-by-both` broken: acks are counted, not tracked per subscriber

`Publisher` keeps one counter `acks(m)`. Both `on from-a.receive` and `on from-b.receive` do `acks(m) := acks(m) + 1`. Once the counter reaches 2, the publisher closes the notice and sends `complete(m)`. The counter does not record which subscriber acknowledged.

Subscriber A re-acknowledges every duplicate it receives (`done(m)` true -> `acks.send(ack-a(m))`). The timer is `AnyTimeTimeout`, so it may fire at any time.

Run (the checker, `allium-explore spec.allium --libraries libraries`, reports a counterexample in 6 steps):
1. `publish(m)` sends `for-a(m)` and `for-b(m)`, sets `stage` to open and sets the timer.
2. A receives `for-a(m)`, handles it and sends `ack-a(m)`.
3. The timer fires before B has handled anything (B's message is still queued or has been lost). The publisher resends `for-a(m)` and `for-b(m)`.
4. A receives the duplicate and sends a second `ack-a(m)`.
5. The publisher receives both `ack-a(m)` messages. `acks(m)` reaches 2, so `stage` becomes closed and `complete(m)` is sent.

`complete(m)` is now emitted, but `b-handled` has no `handled-b(m)`. This breaks the guarantee that a notice is complete only once both subscribers have handled it. It happens even with no message loss. Loss of `for-b` makes it permanent.

Fix: track `acked-a(m)` and `acked-b(m)` as separate booleans, and complete when both are true.

## Other claims
`a-handles-once` and `b-handles-once` show no violation within the search scope. The checker reports `deadlock-free` the same way.
