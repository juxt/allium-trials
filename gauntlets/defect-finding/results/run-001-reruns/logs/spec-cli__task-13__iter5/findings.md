# Findings

## 1. `complete-only-if-handled-by-both` is broken: SubscriberA acknowledges before handling

Guarantee broken: "A notice is marked complete only once both subscribers have handled it."

Cause: `SubscriberA` handles `for-a(m)` by setting `pending(m)` and sending `ack-a(m)` straight away. The `handled-a` event is emitted later, by the separate `work` action. SubscriberB sets `done` and emits `handled-b` before it acks. The publisher treats an ack as proof of handling, so it can close and complete a notice while A has not yet handled it.

Counterexample (5 steps, found by `allium-explore`, which reports the claim as failing):
1. `publisher.publish(n1)` sends `for-a(n1)` and `for-b(n1)`.
2. A receives `for-a(n1)`. It sets `pending(n1)` and sends `ack-a(n1)`. `work` does not run.
3. The publisher receives `ack-a(n1)` and sets `a-acked(n1)`.
4. B receives `for-b(n1)`. It emits `handled-b(n1)` and sends `ack-b(n1)`.
5. The publisher receives `ack-b(n1)`. Both acks are now in, so it sets stage to closed and sends `complete(n1)`.

`completes` now holds `complete(n1)`, but `a-handled` is empty.

Fix: have A send the ack only after `work` has handled the notice, as B does. Alternatively, have the publisher complete on `handled` events.

## No other bugs found

`a-handles-once` and `b-handles-once` show no violation within the searched scope: 2 notices, 12 steps. They are not proved for every size. I am not reporting any other bug.
