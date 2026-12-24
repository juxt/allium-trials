# Findings

## 1. `complete-only-if-handled-by-both` is broken: SubscriberA acknowledges before it handles

**Guarantee broken:** `Broadcast.complete-only-if-handled-by-both`. A notice is marked complete only once both subscribers have handled it.

**Cause:** In `SubscriberA`, `on inbox.receive` sets `pending(m) := true` and sends `ack-a(m)` straight away. The `handled-a(m)` event is only emitted later, by the separate `work` action. `work` can be delayed indefinitely. Nothing makes the publisher wait for it. The publisher treats `ack-a` as proof of handling. `SubscriberB` handles first and acks in the same step, so it does not have this problem.

**Run** (ideal world, no loss, no crash):
1. `publish(m)` sends `for-a(m)` and `for-b(m)`, and sets `stage(m) := open`.
2. A receives `for-a(m)`. It sets `pending(m)` and sends `ack-a(m)`. `work(m)` has not run.
3. B receives `for-b(m)`. It emits `handled-b(m)` and sends `ack-b(m)`.
4. The publisher receives `ack-a(m)` and sets `a-acked`. It then receives `ack-b(m)`, sets `stage(m) := closed` and sends `complete(m)`.
5. The state is now `completes = [complete(m)]` and `a-handled = []`. The count of `handled-a` for `m` is 0, so the guarantee is violated.

If `work(m)` never runs, the violation is permanent.
