# Findings

## 1. Notice completed before subscriber A has handled it
Guarantee broken: `complete-only-if-handled-by-both`. The checker reports `fails`, with a shortest counterexample of 5 steps.

`SubscriberA` acknowledges on receipt. It only sets `pending(m)` and sends `ack-a(m)`. The `handled-a` event is emitted later, by the separate `work` action. The publisher treats an ack as proof of handling.

Run (no loss or crash needed):
1. `publisher.publish(m)` sends `for-a(m)` and `for-b(m)`.
2. B receives `for-b(m)`, emits `handled-b(m)` and acks.
3. A receives `for-a(m)`. It sets `pending(m)` and sends `ack-a(m)`. `work(m)` has not run.
4. The publisher receives `ack-b(m)`, then `ack-a(m)`. Both are acked, so it sends `complete(m)`.
5. `completes` now holds `complete(m)` while `a-handled` is empty. The guarantee is violated.

Fix: A should ack only after it has handled the notice, or the publisher should complete on the `handled` events.

Checker detail: the claim's proof fails on the `a.work` step and the ack-receive steps. The other claims came out as follows:
- `a-handles-once` and `b-handles-once`: no violation within the scope.
- `deadlock-free`: no violation within the scope.
- The three prefix claims: proved, assuming, and vacuous.
